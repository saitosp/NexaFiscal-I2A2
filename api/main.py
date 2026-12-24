"""
FastAPI REST API for NFe extraction system (hardened).
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    Header,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware

from agents.integration_agent import IntegrationAgent
from api.schemas import (
    AgentLogSummary,
    BatchStatusResponse,
    ChatHistoryResponse,
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
    DocumentDetail,
    DocumentSummary,
    DocumentUploadResponse,
    ProcessingQueueItem,
    SefazPasswordRequest,
    SefazSyncRequest,
    StatisticsResponse,
)
from api.security import (
    MAX_UPLOAD_BYTES,
    UPLOAD_ROOT,
    get_cors_origins,
    is_api_key_valid,
    sanitize_upload_destination,
    validate_path_within_dir,
)
from dotenv import load_dotenv

load_dotenv()

from database import AgentLogRepository, ProcessingQueueRepository, get_session, init_db
from services.batch_service import BatchService
from services.document_service import DocumentService
from services.sefaz_service import SefazService
from workflow_graph import process_invoice


def verify_api_key(x_api_key: Optional[str] = Header(default=None, alias="X-API-Key")) -> None:
    """Exige X-API-Key válida em todos os endpoints /api/*."""
    ok, status_code, detail = is_api_key_valid(x_api_key)
    if not ok:
        raise HTTPException(status_code=status_code, detail=detail)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    worker_task = asyncio.create_task(batch_worker())
    try:
        yield
    finally:
        worker_task.cancel()
        try:
            await worker_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="NFe Extraction API",
    description="API REST para extração automatizada de dados de notas fiscais brasileiras",
    version="1.1.0",
    lifespan=lifespan,
)

cors_origins = get_cors_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials="*" not in cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)


@app.get("/")
async def root():
    """Health check endpoint público."""
    return {
        "status": "online",
        "service": "NFe Extraction API",
        "version": "1.1.0",
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/api/documents/upload", response_model=DocumentUploadResponse, dependencies=[Depends(verify_api_key)])
async def upload_document(file: UploadFile = File(...)):
    """Upload e processamento de documento fiscal com proteção contra path traversal e limite de tamanho."""
    allowed_extensions = ["xml", "pdf", "jpg", "jpeg", "png"]
    try:
        target_path, safe_filename = sanitize_upload_destination(UPLOAD_ROOT, file.filename or "", allowed_extensions)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        content = await file.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Arquivo excede o limite de {MAX_UPLOAD_BYTES // (1024 * 1024)} MB",
            )
        target_path.write_bytes(content)

        result = await asyncio.to_thread(process_invoice, str(target_path), safe_filename)
        result["filename"] = safe_filename
        result["file_path"] = str(target_path)

        doc_id = DocumentService.save_processed_document(result)

        return DocumentUploadResponse(
            document_id=doc_id,
            filename=safe_filename,
            status="completed" if not result.get("errors") else "failed",
            message="Documento processado com sucesso"
            if not result.get("errors")
            else "Documento processado com erros",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro no processamento: {str(e)}")
    finally:
        await file.close()


@app.get("/api/documents", response_model=List[DocumentSummary], dependencies=[Depends(verify_api_key)])
async def list_documents(
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    search: Optional[str] = None,
    document_type: Optional[str] = None,
):
    try:
        if search or document_type:
            docs = DocumentService.search_documents(search or "", document_type)
        else:
            docs = DocumentService.get_all_documents(limit, offset)
        return [DocumentSummary.model_validate(doc) for doc in docs]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/documents", dependencies=[Depends(verify_api_key)])
async def delete_all_documents():
    """Deleta todos os documentos do banco (requer X-API-Key)."""
    try:
        count = DocumentService.delete_all_documents()
        return {
            "success": True,
            "message": f"{count} documentos foram deletados com sucesso",
            "deleted_count": count,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/documents/{document_id}", response_model=DocumentDetail, dependencies=[Depends(verify_api_key)])
async def get_document(document_id: int):
    doc = DocumentService.get_document_by_id(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    return DocumentDetail.model_validate(doc)


@app.get(
    "/api/documents/{document_id}/logs",
    response_model=List[AgentLogSummary],
    dependencies=[Depends(verify_api_key)],
)
async def get_document_logs(document_id: int):
    doc = DocumentService.get_document_by_id(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")

    session = get_session()
    try:
        logs = AgentLogRepository.get_logs_by_document(session, document_id)
        return [AgentLogSummary.model_validate(log) for log in logs]
    finally:
        session.close()


@app.get("/api/statistics", response_model=StatisticsResponse, dependencies=[Depends(verify_api_key)])
async def get_statistics():
    try:
        stats = DocumentService.get_statistics()
        return StatisticsResponse(**stats)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/queue", response_model=List[ProcessingQueueItem], dependencies=[Depends(verify_api_key)])
async def get_queue(limit: int = Query(default=10, le=50)):
    session = get_session()
    try:
        items = ProcessingQueueRepository.get_pending_items(session, limit)
        return [ProcessingQueueItem.model_validate(item) for item in items]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@app.get("/api/queue/batch/{batch_id}", response_model=BatchStatusResponse, dependencies=[Depends(verify_api_key)])
async def get_batch_status(batch_id: str):
    session = get_session()
    try:
        status = ProcessingQueueRepository.get_batch_status(session, batch_id)
        return BatchStatusResponse(**status)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


# ========== BATCH PROCESSING ENDPOINTS ==========


@app.post("/api/batch/upload", dependencies=[Depends(verify_api_key)])
async def upload_batch(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Nenhum arquivo enviado")

    allowed_extensions = ["xml", "pdf", "jpg", "jpeg", "png"]
    files_data = []

    for file in files:
        try:
            target_path, safe_filename = sanitize_upload_destination(
                UPLOAD_ROOT, file.filename or "", allowed_extensions
            )
            file_content = await file.read()
            if len(file_content) > MAX_UPLOAD_BYTES:
                continue
            target_path.write_bytes(file_content)
            files_data.append(
                {
                    "filename": safe_filename,
                    "file_path": str(target_path),
                    "file_content": file_content,
                }
            )
        except Exception as e:
            print(f"Erro ao salvar {file.filename}: {str(e)}")
        finally:
            await file.close()

    if not files_data:
        raise HTTPException(
            status_code=400,
            detail=f"Nenhum arquivo válido. Use: {', '.join(allowed_extensions)}",
        )

    try:
        batch_id = BatchService.create_batch(files_data)
        return {
            "batch_id": batch_id,
            "total_files": len(files_data),
            "message": f"{len(files_data)} arquivos enfileirados para processamento",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao criar lote: {str(e)}")


@app.get("/api/batch/{batch_id}/status", dependencies=[Depends(verify_api_key)])
async def get_batch_processing_status(batch_id: str):
    try:
        status = BatchService.get_batch_status(batch_id)
        if status["total"] == 0:
            raise HTTPException(status_code=404, detail="Lote não encontrado")
        return status
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/batch/{batch_id}/retry", dependencies=[Depends(verify_api_key)])
async def retry_batch_failures(batch_id: str):
    try:
        count = BatchService.retry_failed(batch_id)
        return {
            "batch_id": batch_id,
            "retried_count": count,
            "message": f"{count} documentos resetados para reprocessamento",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/batches", dependencies=[Depends(verify_api_key)])
async def list_batches(limit: int = Query(default=50, le=100)):
    try:
        batches = BatchService.get_all_batches(limit)
        for batch in batches:
            if batch.get("created_at"):
                batch["created_at"] = batch["created_at"].isoformat()
        return batches
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== BATCH WORKER ==========


def process_queue_item(queue_item):
    """Processa um único item da fila (executado fora do event loop)."""
    try:
        BatchService.mark_processing(queue_item.id)
        result = process_invoice(queue_item.file_path, queue_item.filename)
        result["filename"] = queue_item.filename
        result["file_path"] = queue_item.file_path

        if result.get("errors"):
            error_msg = "; ".join(str(e) for e in result["errors"])
            BatchService.mark_failed(queue_item.id, error_msg)
        else:
            doc_id = DocumentService.save_processed_document(result)
            BatchService.mark_completed(queue_item.id, doc_id)
    except Exception as e:
        BatchService.mark_failed(queue_item.id, str(e))


async def batch_worker():
    """Worker assíncrono que delega processamento síncrono (OCR/LLM) para threadpool."""
    while True:
        try:
            pending_items = await asyncio.to_thread(BatchService.get_next_pending, 5)
            if pending_items:
                for item in pending_items:
                    try:
                        await asyncio.to_thread(process_queue_item, item)
                    except Exception as e:
                        print(f"Erro ao processar item {item.id}: {str(e)}")
            else:
                await asyncio.sleep(5)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"Erro no worker: {str(e)}")
            await asyncio.sleep(10)


@app.post("/api/batch/{batch_id}/process", dependencies=[Depends(verify_api_key)])
async def start_batch_processing(batch_id: str, background_tasks: BackgroundTasks):
    """Agenda itens pendentes distintos (sem duplicar o mesmo item na fila)."""
    try:
        status = BatchService.get_batch_status(batch_id)
        if status["total"] == 0:
            raise HTTPException(status_code=404, detail="Lote não encontrado")
        if status["pending"] == 0:
            return {"batch_id": batch_id, "message": "Nenhum documento pendente para processar"}

        pending_items = BatchService.get_next_pending(limit=10)
        scheduled = 0
        for item in pending_items:
            if getattr(item, "batch_id", None) == batch_id:
                BatchService.mark_processing(item.id)
                background_tasks.add_task(process_queue_item, item)
                scheduled += 1

        return {
            "batch_id": batch_id,
            "message": f"Processamento iniciado para {scheduled} documentos",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== SEFAZ INTEGRATION ENDPOINTS ==========


@app.post("/api/sefaz/certificates", dependencies=[Depends(verify_api_key)])
async def upload_certificate(
    file: UploadFile = File(...),
    password: str = Form(...),
    name: str = Form(...),
    environment: str = Form(default="homologation"),
):
    """Upload de certificado digital A1 (.pfx/.p12) recebendo senha no corpo multipart (Form)."""
    allowed_extensions = ["pfx", "p12"]
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Formato não suportado. Use: {', '.join(allowed_extensions)}",
        )

    try:
        certificate_content = await file.read()
        if len(certificate_content) > 5 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Certificado excede o limite de 5 MB")

        return SefazService.process_certificate(
            certificate_file=certificate_content,
            password=password,
            name=name,
            environment=environment,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao processar certificado: {str(e)}")
    finally:
        await file.close()


@app.get("/api/sefaz/certificates", dependencies=[Depends(verify_api_key)])
async def list_certificates():
    try:
        return SefazService.list_certificates()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/sefaz/certificates/{credential_id}", dependencies=[Depends(verify_api_key)])
async def delete_certificate(credential_id: int):
    try:
        if SefazService.delete_certificate(credential_id):
            return {"message": "Certificado removido com sucesso"}
        raise HTTPException(status_code=404, detail="Certificado não encontrado")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sefaz/certificates/{credential_id}/test", dependencies=[Depends(verify_api_key)])
async def test_certificate(credential_id: int, payload: SefazPasswordRequest):
    """Testa certificado recebendo senha via corpo JSON (nunca via query string)."""
    try:
        return SefazService.test_certificate(credential_id, payload.password)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sefaz/sync", dependencies=[Depends(verify_api_key)])
async def sync_nfe_from_sefaz(payload: SefazSyncRequest):
    """Sincroniza NFe da SEFAZ (recebendo credenciais via corpo JSON)."""
    try:
        agent = IntegrationAgent()
        result = agent.consultar_nfe_destinadas(
            credential_id=payload.credential_id,
            password=payload.password,
            cnpj=payload.cnpj,
            uf=payload.uf,
            environment=payload.environment,
        )
        return {
            "success": result["success"],
            "message": result["message"],
            "documents_found": len(result.get("documents", [])),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sefaz/status/{credential_id}", dependencies=[Depends(verify_api_key)])
async def get_sefaz_status(credential_id: int, payload: SefazPasswordRequest):
    """Verifica status SEFAZ via POST + JSON body (evita senha em URL/logs HTTP)."""
    try:
        agent = IntegrationAgent()
        return agent.get_integration_status(credential_id, payload.password)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== CHAT ENDPOINTS ==========


@app.post("/api/chat/session", response_model=ChatSessionResponse, dependencies=[Depends(verify_api_key)])
async def create_chat_session(request: ChatSessionCreate):
    from services.chat_service import ChatService

    db = get_session()
    try:
        return ChatService.create_session(db, user_id=request.user_id, title=request.title)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.post("/api/chat/message", response_model=ChatMessageResponse, dependencies=[Depends(verify_api_key)])
async def send_chat_message(request: ChatMessageCreate):
    from services.chat_service import ChatService

    try:
        safe_file_path = validate_path_within_dir(request.uploaded_file_path, UPLOAD_ROOT)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    db = get_session()
    try:
        return ChatService.process_message(
            db,
            session_id=request.session_id,
            user_message=request.message,
            uploaded_file_path=safe_file_path,
            uploaded_filename=request.uploaded_filename,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.get("/api/chat/history/{session_id}", response_model=ChatHistoryResponse, dependencies=[Depends(verify_api_key)])
async def get_chat_history(session_id: str, limit: int = Query(50)):
    from services.chat_service import ChatService

    db = get_session()
    try:
        messages = ChatService.get_conversation_history(db, session_id, limit=limit)
        return {"session_id": session_id, "messages": messages}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.get("/api/chat/sessions", dependencies=[Depends(verify_api_key)])
async def list_chat_sessions(user_id: str = Query("default"), limit: int = Query(20)):
    from services.chat_service import ChatService

    db = get_session()
    try:
        sessions = ChatService.list_sessions(db, user_id=user_id, limit=limit)
        return {"sessions": sessions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.delete("/api/chat/session/{session_id}", dependencies=[Depends(verify_api_key)])
async def delete_chat_session(session_id: str):
    from services.chat_service import ChatService

    db = get_session()
    try:
        if ChatService.delete_session(db, session_id):
            return {"success": True, "message": "Sessão deletada com sucesso"}
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
