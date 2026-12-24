"""
Testes da escolha entre Groq e OpenRouter.

Um servidor HTTP local imita os dois serviços; nenhuma chave real nem internet é necessária.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import utils.ai_client as ai_client
import workflow_graph
from agents.critic_agent import CriticAgent
from agents.orchestrator_agent import ChatOrchestratorAgent
from agents.table_mapping_agent import TableMappingAgent

MESSAGES = [{"role": "user", "content": "Olá"}]


def _answer(content="NFe", finish_reason="stop"):
    return {
        "id": "x", "object": "chat.completion", "created": 0, "model": "m",
        "choices": [{"index": 0, "finish_reason": finish_reason, "message": {"role": "assistant", "content": content}}],
    }


@pytest.fixture
def server(monkeypatch):
    """Servidor que guarda as chamadas recebidas e devolve a resposta definida no teste."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            httpd.calls.append({"path": self.path, "auth": self.headers["Authorization"], "body": body})
            data = json.dumps(httpd.reply).encode()
            self.send_response(httpd.status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    httpd.calls, httpd.status, httpd.reply = [], 200, _answer()
    threading.Thread(target=httpd.serve_forever, args=(0.01,), daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_port}"
    monkeypatch.setenv("GROQ_BASE_URL", url)
    monkeypatch.setattr(ai_client, "OPENROUTER_URL", f"{url}/openrouter")
    yield httpd
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ("AI_PROVIDER", "GROQ_API_KEY", "GROQ_MODEL", "OPENROUTER_API_KEY", "OPENROUTER_MODEL"):
        monkeypatch.delenv(name, raising=False)


def _ask():
    return ai_client.get_ai_client().complete(MESSAGES, max_tokens=50, temperature=0.3)


def test_groq_key_uses_groq(server, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "chave-groq")

    assert _ask().text == "NFe"
    assert server.calls[0]["auth"] == "Bearer chave-groq"
    assert server.calls[0]["path"] != "/openrouter"
    assert server.calls[0]["body"]["model"] == "qwen/qwen3.8-27b"


def test_openrouter_key_uses_openrouter_with_free_models(server, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-or")

    assert _ask().text == "NFe"
    call = server.calls[0]
    assert call["path"] == "/openrouter"
    assert call["auth"] == "Bearer chave-or"
    assert len(call["body"]["models"]) == 2
    assert all(model.endswith(":free") for model in call["body"]["models"])
    assert call["body"]["reasoning"] == {"enabled": False}


def test_both_keys_default_to_groq_and_ai_provider_overrides(server, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "chave-groq")
    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-or")
    _ask()
    monkeypatch.setenv("AI_PROVIDER", "OpenRouter")
    _ask()

    assert [call["auth"] for call in server.calls] == ["Bearer chave-groq", "Bearer chave-or"]


def test_model_can_be_changed_in_env(server, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-or")
    monkeypatch.setenv("OPENROUTER_MODEL", "empresa/modelo-novo")
    _ask()

    assert server.calls[0]["body"]["model"] == "empresa/modelo-novo"


@pytest.mark.parametrize(
    "env, expected",
    [
        ({}, "GROQ_API_KEY ou OPENROUTER_API_KEY não configurada"),
        ({"GROQ_API_KEY": "  "}, "GROQ_API_KEY ou OPENROUTER_API_KEY não configurada"),
        ({"AI_PROVIDER": "outro", "GROQ_API_KEY": "k"}, "AI_PROVIDER inválido"),
        ({"AI_PROVIDER": "openrouter", "GROQ_API_KEY": "k"}, "OPENROUTER_API_KEY não configurada"),
    ],
)
def test_invalid_configuration_explains_what_to_fix(monkeypatch, env, expected):
    for name, value in env.items():
        monkeypatch.setenv(name, value)

    with pytest.raises(ai_client.AIConfigurationError, match=expected):
        ai_client.get_ai_client()


@pytest.mark.parametrize(
    "provider, status, error, expected",
    [
        ("GROQ", 400, {"message": "decommissioned", "code": "model_decommissioned"}, "informe em GROQ_MODEL"),
        ("GROQ", 404, {"message": "does not exist", "code": "model_not_found"}, "informe em GROQ_MODEL"),
        ("GROQ", 401, {"message": "Invalid API Key", "code": "invalid_api_key"}, "Confira GROQ_API_KEY"),
        ("OPENROUTER", 404, {"message": "No endpoints found", "code": 404}, "informe em OPENROUTER_MODEL"),
        ("OPENROUTER", 400, {"message": "x is not a valid model ID", "code": 400}, "informe em OPENROUTER_MODEL"),
        ("OPENROUTER", 404, {"message": "No endpoints matching your data policy", "code": 404}, "settings/privacy"),
        ("OPENROUTER", 402, {"message": "Insufficient credits", "code": 402}, "Créditos insuficientes"),
        ("OPENROUTER", 429, {"message": "Rate limit", "code": 429}, "Limite de uso"),
        # O OpenRouter também pode devolver erros com HTTP 200
        ("OPENROUTER", 200, {"message": "Provider error", "code": 502}, "erro 502: Provider error"),
    ],
)
def test_service_errors_explain_what_to_fix(server, monkeypatch, provider, status, error, expected):
    monkeypatch.setenv(f"{provider}_API_KEY", "chave-secreta")
    server.status, server.reply = status, {"error": error}

    with pytest.raises(ai_client.AIRequestError, match=expected) as exc:
        _ask()
    assert error["message"] in str(exc.value)
    assert "chave-secreta" not in str(exc.value)


@pytest.mark.parametrize("provider", ["GROQ", "OPENROUTER"])
def test_empty_and_truncated_answers(server, monkeypatch, provider):
    monkeypatch.setenv(f"{provider}_API_KEY", "k")
    server.reply = _answer("parcial", finish_reason="length")
    assert _ask().truncated is True

    server.reply = _answer(None)
    with pytest.raises(ai_client.AIRequestError, match="não devolveu texto"):
        _ask()


def test_retired_model_marks_document_as_failed_at_classification(server, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    server.status = 400
    server.reply = {"error": {"message": "decommissioned", "code": "model_decommissioned"}}

    result = workflow_graph.classify_node(
        {"filename": "nota.pdf", "processed_data": {"text": "DANFE", "image_base64": None}, "errors": []}
    )

    assert result["status"] == "error"
    assert "informe em GROQ_MODEL" in result["errors"][0]


def test_non_json_extraction_is_reported_as_error(server, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    server.reply = _answer("Não consegui ler a nota.")

    result = workflow_graph.extract_node(
        {"processed_data": {"text": "DANFE"}, "classification": {"file_format": "pdf"}, "errors": []}
    )

    assert result["status"] == "error"
    assert "formato esperado" in result["errors"][0]


def test_chat_agents_use_the_selected_provider(server, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    server.reply = _answer(json.dumps({"agent": "data_query", "quality_score": 91, "valor_total": "Total"}))

    assert ChatOrchestratorAgent().analyze_intent("Quantas notas?")["agent"] == "data_query"
    assert CriticAgent().review_output("p", "r", "general")["quality_score"] == 91
    assert TableMappingAgent().auto_map_columns(["Total"]) == {"valor_total": "Total"}
    assert {call["path"] for call in server.calls} == {"/openrouter"}


def test_chat_agents_still_work_without_any_key():
    assert ChatOrchestratorAgent().analyze_intent("Oi")["agent"] == "general"
    assert CriticAgent().review_output("p", "r", "general")["approved"] is True
    assert TableMappingAgent().auto_map_columns(["valor_total"])["valor_total"] == "valor_total"
