# ============================================================================
# CAPA: Contratos de datos (Pydantic) del Módulo IV
# Definen qué JSON entra y qué JSON sale. Si lo que llega no cumple → 422.
# ============================================================================
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.agent import AgentChatRequest


class ConversationCreated(BaseModel):
    """Respuesta de P02: solo el UUID de la conversación nueva."""
    conversation_id: UUID


class ConversationSummary(ConversationCreated):
    """Un elemento de la lista de conversaciones."""
    created_at: str


class Message(BaseModel):
    """Un mensaje del historial. Solo se permiten estos dos roles."""
    role: Literal["user", "assistant"]
    content: str


class MessagesResponse(ConversationCreated):
    """Respuesta de GET .../messages (P03, P06, P07)."""
    messages: list[Message]


class ConversationReplyRequest(AgentChatRequest):
    """Body de POST .../messages. Hereda TODO del agente del Módulo III:
    question (3–2000 caracteres), temperature, top_p, max_tokens,
    confirm_actions y max_steps (1–5). Por eso P12 da 422 en question y max_steps."""


class ConversationReplyResponse(ConversationCreated):
    """Respuesta 200 de POST .../messages."""
    answer: str
    model: str
    tools_used: list[str]
    context_messages: int = Field(description="Mensajes previos enviados al LLM como contexto")


class MemoryCreate(BaseModel):
    """Body de P09: el hecho que se quiere recordar."""
    fact: str = Field(min_length=3, max_length=300)


class MemoryItem(MemoryCreate):
    """Una memoria guardada, con su identificador (lo usa P11 para borrarla)."""
    memory_id: UUID
