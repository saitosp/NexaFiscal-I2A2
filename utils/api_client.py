"""Helper compartilhado para chamadas autenticadas do frontend Streamlit à API FastAPI."""

from __future__ import annotations

import os
from typing import Dict

from dotenv import load_dotenv

load_dotenv()


def get_api_url() -> str:
    """Retorna a URL base da API FastAPI sem barra final."""
    return os.getenv("NEXAFISCAL_API_URL", "http://localhost:8000").rstrip("/")


def get_api_headers() -> Dict[str, str]:
    """Retorna os cabeçalhos de autenticação (X-API-Key) para requisições à API."""
    api_key = os.getenv("NEXAFISCAL_API_KEY", "").strip()
    return {"X-API-Key": api_key} if api_key else {}
