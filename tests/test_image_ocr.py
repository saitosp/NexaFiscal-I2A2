"""Testes do OCR de imagens. Não dependem do Tesseract instalado nem de GROQ_API_KEY."""
import pytest
from PIL import Image

import utils.file_processor as fp
import workflow_graph


@pytest.fixture
def image_path(tmp_path):
    path = tmp_path / "nota.png"
    Image.new("RGB", (40, 20), "white").save(path)
    return str(path)


def _ocr_raises(monkeypatch, exc):
    def fake_ocr(*args, **kwargs):
        raise exc

    monkeypatch.setattr(fp.pytesseract, "image_to_string", fake_ocr)


def test_missing_tesseract_is_reported_as_failure(monkeypatch, image_path):
    # Usa o pytesseract real apontando para um executável inexistente
    monkeypatch.setattr(fp.pytesseract.pytesseract, "tesseract_cmd", "/nao/existe/tesseract")

    result = fp.process_image(image_path)

    assert result["success"] is False
    assert result["format"] == "image"
    assert "Tesseract OCR não encontrado" in result["error"]
    assert "text" not in result


def test_missing_portuguese_language_is_reported_as_failure(monkeypatch, image_path):
    _ocr_raises(
        monkeypatch,
        fp.pytesseract.TesseractError(1, "Error opening data file /tessdata/por.traineddata"),
    )

    result = fp.process_image(image_path)

    assert result["success"] is False
    assert "Idioma português (por) não instalado" in result["error"]


def test_other_tesseract_error_keeps_original_message(monkeypatch, image_path):
    _ocr_raises(monkeypatch, fp.pytesseract.TesseractError(1, "falha qualquer"))

    result = fp.process_image(image_path)

    assert result["success"] is False
    assert "falha qualquer" in result["error"]


def test_missing_pytesseract_package_is_reported_as_failure(monkeypatch, image_path):
    monkeypatch.setattr(fp, "pytesseract", None)

    result = fp.process_image(image_path)

    assert result["success"] is False
    assert "pytesseract não instalados" in result["error"]


def test_invalid_image_is_reported_as_failure(tmp_path):
    path = tmp_path / "corrompida.png"
    path.write_bytes(b"isto nao e uma imagem")

    assert fp.process_image(str(path))["success"] is False


@pytest.mark.parametrize("text", ["NOTA FISCAL 123", ""])
def test_successful_ocr_still_works(monkeypatch, image_path, text):
    # Imagem sem texto legível continua válida: a IA ainda pode analisá-la visualmente
    monkeypatch.setattr(fp.pytesseract, "image_to_string", lambda *a, **k: text)

    result = fp.process_image(image_path)

    assert result["success"] is True
    assert result["text"] == text
    assert result["image_base64"]


def test_workflow_stops_before_ai_when_tesseract_is_missing(monkeypatch, image_path):
    monkeypatch.setattr(fp.pytesseract.pytesseract, "tesseract_cmd", "/nao/existe/tesseract")

    def fail_if_called():
        raise AssertionError("A IA não deve ser chamada quando o OCR falha")

    monkeypatch.setattr(workflow_graph, "ClassificationAgent", fail_if_called)

    result = workflow_graph.process_invoice(image_path, "nota.png")

    assert len(result["errors"]) == 1
    assert "Tesseract OCR não encontrado" in result["errors"][0]
