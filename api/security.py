"""Utilitários de segurança para a API REST do NexaFiscal."""

from __future__ import annotations

import hmac
import os
import uuid
from pathlib import Path
from typing import Iterable, Optional

UPLOAD_ROOT = Path("data/uploads").resolve()
MAX_UPLOAD_BYTES = int(os.getenv("NEXAFISCAL_MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))
DEFAULT_ALLOWED_ORIGINS = ["http://localhost:5000", "http://localhost:8501"]


def get_cors_origins() -> list[str]:
    raw = os.getenv("NEXAFISCAL_CORS_ORIGINS", "").strip()
    if not raw:
        return list(DEFAULT_ALLOWED_ORIGINS)
    origins = [o.strip() for o in raw.split(",") if o.strip()]
    return origins or list(DEFAULT_ALLOWED_ORIGINS)


def is_api_key_valid(provided_key: Optional[str]) -> tuple[bool, int, str]:
    """Valida cabeçalho X-API-Key em tempo constante (fail-closed por padrão)."""
    expected = os.getenv("NEXAFISCAL_API_KEY", "").strip()
    if not expected:
        if os.getenv("NEXAFISCAL_ALLOW_UNAUTHENTICATED_DEV", "").lower() == "true":
            return True, 200, "ok"
        return (
            False,
            503,
            "NEXAFISCAL_API_KEY não configurada no servidor. Configure a chave no ambiente (.env).",
        )
    if not provided_key or not hmac.compare_digest(provided_key, expected):
        return False, 401, "API key inválida ou ausente (envie o cabeçalho X-API-Key)."
    return True, 200, "ok"


def sanitize_upload_destination(
    upload_dir: str | Path,
    original_filename: str,
    allowed_extensions: Iterable[str],
) -> tuple[Path, str]:
    """Gera destino seguro dentro de upload_dir usando UUID (elimina path traversal)."""
    safe_base = Path(os.path.basename(original_filename or "")).name
    if "." not in safe_base:
        raise ValueError("Arquivo sem extensão válida.")
    ext = safe_base.rsplit(".", 1)[-1].lower()
    allowed = {e.lower().lstrip(".") for e in allowed_extensions}
    if ext not in allowed:
        raise ValueError(f"Formato não suportado. Use: {', '.join(sorted(allowed))}")

    base_dir = Path(upload_dir).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)
    target = (base_dir / f"{uuid.uuid4().hex}.{ext}").resolve()
    if base_dir not in target.parents:
        raise ValueError("Caminho de upload inválido.")
    return target, safe_base


def validate_path_within_dir(candidate_path: Optional[str], base_dir: str | Path = UPLOAD_ROOT) -> Optional[str]:
    """Garante que um caminho informado pelo cliente permaneça estritamente dentro de base_dir."""
    if not candidate_path:
        return None
    root = Path(base_dir).resolve()
    resolved = Path(candidate_path).resolve()
    if resolved == root or root not in resolved.parents:
        raise ValueError("Caminho de arquivo fora do diretório de uploads permitido.")
    return str(resolved)
