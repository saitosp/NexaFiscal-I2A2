"""
Acesso à IA - escolhe o serviço (Groq ou OpenRouter) conforme a chave configurada no .env
"""
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
REQUEST_TIMEOUT_SECONDS = 120


@dataclass(frozen=True)
class Provider:
    name: str
    key_var: str
    model_var: str
    default_model: str
    models_url: str


# Todos os modelos padrão precisam aceitar imagem (usada em PDF, JPG e PNG).
PROVIDERS = {
    "groq": Provider(
        name="Groq",
        key_var="GROQ_API_KEY",
        model_var="GROQ_MODEL",
        default_model="qwen/qwen3.8-27b",
        models_url="https://console.groq.com/docs/vision",
    ),
    "openrouter": Provider(
        name="OpenRouter",
        key_var="OPENROUTER_API_KEY",
        model_var="OPENROUTER_MODEL",
        # Gratuitos; o segundo é usado se o primeiro falhar
        default_model="google/gemma-4-31b-it:free,google/gemma-4-26b-a4b-it:free",
        models_url="https://openrouter.ai/models?input_modalities=image",
    ),
}


class AIConfigurationError(ValueError):
    """Configuração de IA ausente ou inválida no .env."""


class AIRequestError(RuntimeError):
    """O serviço de IA recusou a chamada ou não devolveu uma resposta utilizável."""


@dataclass(frozen=True)
class AIResponse:
    text: str
    truncated: bool


def _env(name: str) -> str:
    return os.getenv(name, "").strip()


def _select_provider() -> Provider:
    choice = _env("AI_PROVIDER").lower()
    if choice:
        if choice not in PROVIDERS:
            raise AIConfigurationError(f"AI_PROVIDER inválido: '{choice}'. Use 'groq' ou 'openrouter'.")
        provider = PROVIDERS[choice]
        if not _env(provider.key_var):
            raise AIConfigurationError(f"{provider.key_var} não configurada, mas AI_PROVIDER={choice}.")
        return provider

    for provider in PROVIDERS.values():
        if _env(provider.key_var):
            return provider
    raise AIConfigurationError(
        "GROQ_API_KEY ou OPENROUTER_API_KEY não configurada. "
        "Preencha uma delas no .env para usar PDF, imagem e chat."
    )


class AIClient:
    """Cliente único usado por todos os agentes."""

    def __init__(self, provider: Provider):
        self.provider = provider
        self._api_key = _env(provider.key_var)
        configured = _env(provider.model_var) or provider.default_model
        self.models = [m.strip() for m in configured.split(",") if m.strip()]

    def complete(self, messages: List[Dict[str, Any]], max_tokens: int, temperature: float) -> AIResponse:
        """
        Envia a conversa à IA e devolve o texto da resposta

        Raises:
            AIRequestError: Se a chamada falhar ou a resposta vier vazia
        """
        if self.provider is PROVIDERS["groq"]:
            text, finish_reason = self._call_groq(messages, max_tokens, temperature)
        else:
            text, finish_reason = self._call_openrouter(messages, max_tokens, temperature)

        text = (text or "").strip()
        if not text:
            raise AIRequestError(
                f"O modelo {self.models[0]} ({self.provider.name}) não devolveu texto. "
                f"Tente outro modelo em {self.provider.model_var} no .env."
            )
        return AIResponse(text=text, truncated=finish_reason == "length")

    def _call_groq(self, messages, max_tokens, temperature):
        import groq

        try:
            completion = groq.Groq(api_key=self._api_key).chat.completions.create(
                model=self.models[0],
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
        except groq.APIStatusError as e:
            body = e.body if isinstance(e.body, dict) else {}
            error = body.get("error") if isinstance(body.get("error"), dict) else body
            raise self._error(e.status_code, error.get("message") or str(e), error.get("code")) from e
        except Exception as e:
            raise AIRequestError(f"Falha ao consultar a IA ({self.provider.name}): {e}") from e
        choice = completion.choices[0]
        return choice.message.content, choice.finish_reason

    def _call_openrouter(self, messages, max_tokens, temperature):
        payload = {
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            # Sem isso, o raciocínio interno de alguns modelos consome o limite de tokens
            "reasoning": {"enabled": False},
        }
        if len(self.models) > 1:
            payload["models"] = self.models
        else:
            payload["model"] = self.models[0]

        try:
            response = requests.post(
                OPENROUTER_URL,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json=payload,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            data = response.json()
        except (requests.RequestException, ValueError) as e:
            raise AIRequestError(f"Falha ao consultar a IA ({self.provider.name}): {e}") from e

        # O OpenRouter pode informar erros com HTTP 200, no corpo ou dentro da resposta
        choices = data.get("choices") or [{}]
        error = data.get("error") or choices[0].get("error")
        if error or not response.ok:
            error = error if isinstance(error, dict) else {"message": str(error or data)}
            raise self._error(error.get("code") or response.status_code, error.get("message") or "", None)
        return (choices[0].get("message") or {}).get("content"), choices[0].get("finish_reason")

    def _error(self, status: Any, detail: str, code: Optional[str]) -> AIRequestError:
        """Traduz o erro do serviço em uma orientação sobre o que ajustar no .env."""
        p = self.provider
        lowered = detail.lower()
        if "data policy" in lowered:
            hint = "Revise as permissões de modelos gratuitos em https://openrouter.ai/settings/privacy."
        elif (
            status == 404
            or code in ("model_decommissioned", "model_not_found")
            or "not a valid model" in lowered
        ):
            hint = (
                f"O modelo {', '.join(self.models)} não está disponível. "
                f"Escolha outro que aceite imagem em {p.models_url} e informe em {p.model_var} no .env."
            )
        elif status == 401:
            hint = f"Chave recusada. Confira {p.key_var} no .env."
        elif status == 402:
            hint = f"Créditos insuficientes. Use um modelo gratuito em {p.model_var} ou adicione créditos."
        elif status in (413, 429):
            hint = "Limite de uso do serviço atingido. Aguarde e tente de novo, ou use uma nota menor."
        else:
            hint = "Falha ao consultar a IA."
        return AIRequestError(f"{hint} [{p.name}, erro {status}: {detail}]")


def get_ai_client() -> AIClient:
    """
    Devolve o cliente do serviço configurado

    Raises:
        AIConfigurationError: Se nenhuma chave estiver configurada ou AI_PROVIDER for inválido
    """
    return AIClient(_select_provider())


def get_optional_ai_client(fallback_notice: str) -> Optional[AIClient]:
    """Como get_ai_client, mas devolve None (com aviso no log) para recursos que funcionam sem IA."""
    try:
        return get_ai_client()
    except AIConfigurationError as e:
        print(f"⚠️ {e} {fallback_notice}")
        return None
