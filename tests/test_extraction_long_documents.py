"""Testes da extração por IA em notas longas. A API da Groq é simulada; nenhuma chave é necessária."""
import json
import re
from types import SimpleNamespace

import groq
import pytest

import workflow_graph

CHARS_PER_TOKEN = 3  # Estimativa conservadora para JSON em português


class FakeGroq:
    """Simula a Groq: extrai os itens presentes no texto recebido e respeita max_tokens."""

    def __init__(self, **kwargs):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, *, messages, max_tokens, **kwargs):
        content = messages[0]["content"]
        prompt = content if isinstance(content, str) else content[0]["text"]
        total = re.search(r"VALOR TOTAL DA NOTA: (\d+)", prompt)
        answer = json.dumps(
            {
                "itens": [
                    {
                        "descricao": name,
                        "quantidade": 1,
                        "valor_unitario": 10.0,
                        "valor_total": 10.0,
                        "cfop": "5102",
                        "cst_icms": "00",
                        "cst_ipi": "",
                        "cst_pis": "01",
                        "cst_cofins": "01",
                    }
                    for name in re.findall(r"Produto fictício \d{3}", prompt)
                ],
                "totais": {"valor_total": int(total.group(1)) if total else 0},
            },
            ensure_ascii=False,
        )
        limit = max_tokens * CHARS_PER_TOKEN
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=answer[:limit]),
                    finish_reason="length" if len(answer) > limit else "stop",
                )
            ]
        )


@pytest.fixture(autouse=True)
def fake_groq(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "chave-ficticia")
    monkeypatch.setattr(groq, "Groq", FakeGroq)


def _extract(num_items):
    lines = [f"Produto fictício {i:03d}  Qtd 1  Unit. 10,00  Total 10,00  CFOP 5102" for i in range(1, num_items + 1)]
    text = "\n".join(["DANFE - NOTA FICTÍCIA", *lines, f"VALOR TOTAL DA NOTA: {num_items * 10}"])
    return workflow_graph.extract_node(
        {
            "processed_data": {"text": text, "image_base64": None},
            "classification": {"file_format": "pdf"},
            "errors": [],
        }
    )


def test_text_after_2000_characters_reaches_the_ai():
    result = _extract(35)

    assert result["extracted_data"]["totais"]["valor_total"] == 350
    assert result["extracted_data"]["itens"][-1]["descricao"] == "Produto fictício 035"


def test_long_invoice_returns_all_items():
    result = _extract(60)

    assert result["errors"] == []
    assert len(result["extracted_data"]["itens"]) == 60


def test_incomplete_ai_response_is_reported_as_error():
    result = _extract(400)

    assert result["status"] == "error"
    assert "resposta da IA foi cortada" in result["errors"][0]


def test_groq_failure_is_reported_as_error(monkeypatch):
    def refuse(self, **kwargs):
        raise RuntimeError("413 Request too large")

    monkeypatch.setattr(FakeGroq, "_create", refuse)

    result = _extract(60)

    assert result["status"] == "error"
    assert "413 Request too large" in result["errors"][0]
