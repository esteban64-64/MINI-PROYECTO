from dataclasses import dataclass
from typing import Any, Protocol


class LLMProviderError(Exception):
    """Error controlado de cualquier proveedor LLM (timeout, HTTP, formato)."""


@dataclass(frozen=True)
class LLMResult:
    content: str
    model: str  # modelo efectivamente servido, si el proveedor lo informa


@dataclass(frozen=True)
class ToolCompletion:
    message: dict[str, Any]  # puede traer content, tool_calls o ambos
    model: str
    finish_reason: str | None = None


class LLMProvider(Protocol):
    """Contrato que el servicio usa sin depender de OpenRouter."""

    async def generate(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        top_p: float = 1.0,
        max_tokens: int = 300,
    ) -> LLMResult: ...


class ToolCallingProvider(Protocol):
    """Contrato del agente: el modelo puede pedir herramientas en vez de responder."""

    async def complete_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        temperature: float = 0.3,
        top_p: float = 1.0,
        max_tokens: int = 300,
    ) -> ToolCompletion: ...
