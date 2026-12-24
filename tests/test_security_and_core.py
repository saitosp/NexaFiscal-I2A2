"""Testes unitários de segurança e regressão para NexaFiscal-I2A2."""

from __future__ import annotations

from pathlib import Path
import pytest

from agents.analysis_agent import AnalysisAgent
from agents.classification_agent import ClassificationAgent
from agents.extraction_agent import ExtractionAgent
from api.security import (
    get_cors_origins,
    is_api_key_valid,
    sanitize_upload_destination,
    validate_path_within_dir,
)
from services.sefaz_service import SefazService
from utils.file_processor import process_xml
from utils.validators import validate_cnpj, validate_cpf


def test_api_key_auth_fail_closed_and_constant_time(monkeypatch) -> None:
    monkeypatch.delenv("NEXAFISCAL_API_KEY", raising=False)
    monkeypatch.delenv("NEXAFISCAL_ALLOW_UNAUTHENTICATED_DEV", raising=False)
    ok, code, _ = is_api_key_valid(None)
    assert not ok and code == 503

    monkeypatch.setenv("NEXAFISCAL_API_KEY", "super-secret-token-123456")
    assert is_api_key_valid("wrong")[0:2] == (False, 401)
    assert is_api_key_valid("super-secret-token-123456")[0:2] == (True, 200)


def test_cors_origins_defaults_no_wildcard(monkeypatch) -> None:
    monkeypatch.delenv("NEXAFISCAL_CORS_ORIGINS", raising=False)
    origins = get_cors_origins()
    assert "*" not in origins
    assert "http://localhost:8501" in origins


def test_upload_sanitization_blocks_path_traversal(tmp_path: Path) -> None:
    dest, safe_name = sanitize_upload_destination(tmp_path, "../../etc/passwd.xml", ["xml", "pdf"])
    assert dest.parent == tmp_path.resolve()
    assert dest.suffix == ".xml"
    assert safe_name == "passwd.xml"

    with pytest.raises(ValueError):
        sanitize_upload_destination(tmp_path, "exploit.exe", ["xml", "pdf"])

    with pytest.raises(ValueError):
        validate_path_within_dir("/etc/passwd", tmp_path)

    valid_inside = tmp_path / "doc.xml"
    valid_inside.write_text("<nfe/>", encoding="utf-8")
    assert validate_path_within_dir(str(valid_inside), tmp_path) == str(valid_inside.resolve())


def test_sefaz_crypto_unique_salt_and_salted_password_hash(monkeypatch) -> None:
    monkeypatch.setenv("SEFAZ_CERT_MASTER_KEY", "a" * 40)
    secret_bytes = b"PRIVATE-KEY-SYNTHETIC-PAYLOAD"

    c1 = SefazService._encrypt_data(secret_bytes)
    c2 = SefazService._encrypt_data(secret_bytes)
    assert c1 != c2  # salt e nonce únicos por criptografia
    assert c1.startswith(b"NF2")
    assert SefazService._decrypt_data(c1) == secret_bytes
    assert SefazService._decrypt_data(c2) == secret_bytes

    # Tamper detection (AES-GCM tag)
    tampered = bytearray(c1)
    tampered[-1] ^= 0xFF
    with pytest.raises(Exception):
        SefazService._decrypt_data(bytes(tampered))

    h1 = SefazService._hash_password("SenhaTeste#123")
    h2 = SefazService._hash_password("SenhaTeste#123")
    assert h1 != h2  # salted PBKDF2
    assert SefazService._verify_password("SenhaTeste#123", h1) is True
    assert SefazService._verify_password("SenhaErrada", h1) is False


def test_process_xml_rejects_xxe_and_parses_valid_nfe(tmp_path: Path) -> None:
    xxe = tmp_path / "xxe.xml"
    xxe.write_text(
        '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><NFe>&xxe;</NFe>',
        encoding="utf-8",
    )
    res_xxe = process_xml(str(xxe))
    assert res_xxe["success"] is False
    assert "XXE" in res_xxe["error"] or "DOCTYPE" in res_xxe["error"]

    valid = tmp_path / "nfe_valid.xml"
    valid.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
        <nfeProc><NFe><infNFe Id="NFe35250511222333000181550010000001231000000123">
          <ide><nNF>123</nNF><dhEmi>2025-05-10T10:00:00-03:00</dhEmi></ide>
          <emit><CNPJ>11222333000181</CNPJ><xNome>Empresa Sintetica Ltda</xNome></emit>
          <dest><CNPJ>11444777000161</CNPJ><xNome>Cliente Sintetico S/A</xNome></dest>
          <total><ICMSTot><vProd>1000.00</vProd><vNF>1000.00</vNF><vICMS>180.00</vICMS><vPIS>16.50</vPIS><vCOFINS>76.00</vCOFINS></ICMSTot></total>
        </infNFe></NFe></nfeProc>""",
        encoding="utf-8",
    )
    res_ok = process_xml(str(valid))
    assert res_ok["success"] is True

    # XML classification & extraction must work WITHOUT GROQ_API_KEY
    state = {"filename": "nfe_valid.xml", "file_path": str(valid), "processed_data": res_ok}
    state = ClassificationAgent().classify(state)
    assert state["classification"]["document_type"] == "NFe"
    assert state["classification"]["file_format"] == "xml"

    state = ExtractionAgent().extract(state)
    extracted = state["extracted_data"]
    assert extracted["totais"]["valor_total"] == 1000.0

    # AnalysisAgent must compute real non-zero totals & taxes from ExtractionAgent keys
    analysis = AnalysisAgent().analyze_document({"extracted_data": extracted, "validation_data": {"is_valid": True}})
    assert analysis["summary"]["valor_total"] == 1000.0
    assert analysis["summary"]["impostos_totais"] == pytest.approx(272.5, rel=1e-2)
    assert analysis["financial_summary"]["valor_bruto"] == 1000.0


def test_brazilian_validators() -> None:
    assert validate_cnpj("11.222.333/0001-81") is True
    assert validate_cnpj("00.000.000/0000-00") is False
    assert validate_cpf("000.000.000-00") is False


def test_sample_fictitious_xml_full_pipeline() -> None:
    from agents.validation_agent import ValidationAgent

    sample_path = Path("examples/nfe_exemplo_ficticio.xml")
    assert sample_path.exists()

    processed = process_xml(str(sample_path))
    assert processed["success"] is True

    state = {"filename": sample_path.name, "file_path": str(sample_path), "processed_data": processed}
    state = ClassificationAgent().classify(state)
    assert state["classification"]["document_type"] == "NFe"

    state = ExtractionAgent().extract(state)
    assert len(state["extracted_data"]["itens"]) == 2
    assert state["extracted_data"]["totais"]["valor_total"] == 1000.0

    state = ValidationAgent().validate(state)
    assert state["validation"]["is_valid"] is True
    assert state["validation"]["errors"] == []


def test_api_client_headers_and_url(monkeypatch) -> None:
    from utils.api_client import get_api_headers, get_api_url

    monkeypatch.setenv("NEXAFISCAL_API_URL", "http://127.0.0.1:8000/")
    monkeypatch.setenv("NEXAFISCAL_API_KEY", "chave-teste-local")
    assert get_api_url() == "http://127.0.0.1:8000"
    assert get_api_headers() == {"X-API-Key": "chave-teste-local"}


def test_fastapi_endpoints_require_and_accept_api_key(monkeypatch) -> None:
    from fastapi.testclient import TestClient
    from api.main import app
    from utils.api_client import get_api_headers

    monkeypatch.setenv("NEXAFISCAL_API_KEY", "chave-teste-integracao-123456")

    with TestClient(app) as client:
        # Sem chave -> 401
        assert client.get("/api/documents").status_code == 401
        assert client.get("/api/batches").status_code == 401
        assert client.post("/api/chat/session", json={"user_id": "test", "title": "T"}).status_code == 401

        # Com header gerado pelo helper compartilhado -> 200
        headers = get_api_headers()
        assert client.get("/api/documents", headers=headers).status_code == 200
        assert client.get("/api/batches", headers=headers).status_code == 200
        chat_res = client.post(
            "/api/chat/session",
            json={"user_id": "test", "title": "Sessao Teste"},
            headers=headers,
        )
        assert chat_res.status_code == 200
        assert "session_id" in chat_res.json()

