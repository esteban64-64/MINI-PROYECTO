# ============================================================================
# Contratos del agente (Módulo III). El Módulo IV los reutiliza en
# ConversationReplyRequest, así que estas reglas también aplican a P04–P18.
# ============================================================================
from pydantic import Field

from app.schemas.chat import ChatRequest, ChatResponse


class AgentChatRequest(ChatRequest):
    # Permiso para herramientas de ESCRITURA (create_study_task).
    # false → la herramienta se niega (P17); true → se ejecuta (P18).
    confirm_actions: bool = Field(
        default=False,
        description=(
            "Confirma acciones de escritura "
            "en este laboratorio."
        ),
    )

    # Cuántas vueltas puede dar el ciclo LLM ↔ herramientas. Fuera de 1–5 → 422 (P12).
    max_steps: int = Field(
        default=3,
        ge=1,
        le=5,
        description=(
            "Número máximo de rondas con el LLM."
        ),
    )


class AgentChatResponse(ChatResponse):
    tools_used: list[str]  # nombres de las herramientas que el LLM pidió
