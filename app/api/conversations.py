# ============================================================================
# CAPA: Router / controlador HTTP (Módulo IV)
# Recibe las peticiones de Swagger, valida (Pydantic), llama al servicio y
# traduce las excepciones del dominio a códigos HTTP (404, 422, 502...).
# NO habla con SQLite ni con OpenRouter directamente.
# ============================================================================
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.chat import build_provider
from app.core.config import get_settings
from app.guardrails.service import (
    GuardrailService,
    GuardrailViolation,
    OutputGuardrailViolation,
)
from app.memory.repository import MemoryRepository
from app.providers.base import LLMProviderError
from app.schemas.conversation import (
    ConversationCreated,
    ConversationReplyRequest,
    ConversationReplyResponse,
    ConversationSummary,
    MemoryCreate,
    MemoryItem,
    MessagesResponse,
)
from app.services.agent_service import AgentExecutionError, AgentService
from app.services.conversation_service import (
    ConversationNotFound,
    ConversationService,
    MemoryLimitReached,
)

logger = logging.getLogger(__name__)

# Todas las rutas de este archivo empiezan por /api/v1/conversations
router = APIRouter(prefix="/api/v1/conversations", tags=["conversations (Módulo IV)"])


def get_conversation_service() -> ConversationService:
    """Arma el servicio con todas sus piezas. FastAPI la llama en cada request (Depends).

    En los tests se reemplaza con app.dependency_overrides por un proveedor falso.
    """
    settings = get_settings()  # lee el .env (ruta de la base, límite de contexto)
    return ConversationService(
        repository=MemoryRepository(settings.memory_db_path),  # SQLite
        agent=AgentService(build_provider()),                   # agente del Módulo III + OpenRouter
        guardrails=GuardrailService(),                          # reglas de entrada/salida
        max_context_messages=settings.max_context_messages,     # ventana: últimos 8 mensajes
    )


def not_found(exc: ConversationNotFound) -> HTTPException:
    """Convierte 'la conversación no existe' en HTTP 404 (P13)."""
    return HTTPException(status_code=404, detail=str(exc))


# P02 / P08: crear conversación → 201 con un UUID nuevo
@router.post("", response_model=ConversationCreated, status_code=201)
def create_conversation(service: ConversationService = Depends(get_conversation_service)):
    return {"conversation_id": service.create()}


# Extra: listar todas las conversaciones (sirvió para P13: comprobar que no se creó ninguna)
@router.get("", response_model=list[ConversationSummary])
def list_conversations(service: ConversationService = Depends(get_conversation_service)):
    return service.list_conversations()


# P03 / P06 / P07: consultar el historial de una conversación
# `conversation_id: UUID` → si no tiene formato de UUID, FastAPI responde 422 solo
@router.get("/{conversation_id}/messages", response_model=MessagesResponse)
def get_messages(
    conversation_id: UUID,
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        messages = service.messages(str(conversation_id))
    except ConversationNotFound as exc:
        raise not_found(exc) from exc  # P13: UUID válido pero inexistente → 404
    return {"conversation_id": conversation_id, "messages": messages}


# P04, P05, P08, P10, P14, P16–P18: ENVIAR UNA PREGUNTA (el flujo principal del diagrama)
# `request: ConversationReplyRequest` → Pydantic valida el body; si falla → 422 (P12)
@router.post("/{conversation_id}/messages", response_model=ConversationReplyResponse)
async def send_message(
    conversation_id: UUID,
    request: ConversationReplyRequest,
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        # Delega TODO el trabajo al servicio (guardrails, historial, agente, guardado)
        result, context_count = await service.reply(
            str(conversation_id),
            request.question,
            temperature=request.temperature,
            top_p=request.top_p,
            max_tokens=request.max_tokens,
            confirm_actions=request.confirm_actions,
            max_steps=request.max_steps,
        )
    except ConversationNotFound as exc:
        raise not_found(exc) from exc  # 404
    # OutputGuardrailViolation hereda de GuardrailViolation: debe capturarse primero
    except OutputGuardrailViolation as exc:
        # P15: el modelo devolvió algo prohibido (p. ej. un secreto) → 502
        logger.warning("Salida bloqueada por guardrail: %s", exc)
        raise HTTPException(status_code=502, detail="Respuesta bloqueada por guardrails") from exc
    except GuardrailViolation as exc:
        # P14: la pregunta del usuario está prohibida → 422 (no se llamó al LLM)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (AgentExecutionError, LLMProviderError) as exc:
        # Falló OpenRouter (timeout, 429...) o el agente agotó max_steps → 502
        logger.warning("Fallo del agente: %s", exc, exc_info=exc.__cause__)
        # Mensajes fijos: nunca incluyen la API key ni el cuerpo del proveedor
        raise HTTPException(
            status_code=502,
            detail=f"No se pudo completar la ejecución del agente: {exc}",
        ) from exc

    # Respuesta 200: context_messages = cuántos mensajes previos recibió el LLM
    return {
        "conversation_id": conversation_id,
        "answer": result.answer,
        "model": result.model,
        "tools_used": result.tools_used,  # herramientas PEDIDAS (no garantiza que se ejecutaran)
        "context_messages": context_count,
    }


# P10: listar memorias explícitas de una conversación
@router.get("/{conversation_id}/memories", response_model=list[MemoryItem])
def list_memories(
    conversation_id: UUID,
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        return service.memories(str(conversation_id))
    except ConversationNotFound as exc:
        raise not_found(exc) from exc


# P09: guardar una memoria explícita → 201 con memory_id
@router.post("/{conversation_id}/memories", response_model=MemoryItem, status_code=201)
def add_memory(
    conversation_id: UUID,
    request: MemoryCreate,
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        return service.remember(str(conversation_id), request.fact)
    except ConversationNotFound as exc:
        raise not_found(exc) from exc
    except GuardrailViolation as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc  # el hecho también pasa por el guardrail
    except MemoryLimitReached as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc  # máximo 10 memorias


# P11: borrar una memoria → 204 (sin contenido). No borra el historial.
@router.delete("/{conversation_id}/memories/{memory_id}", status_code=204)
def delete_memory(
    conversation_id: UUID,
    memory_id: UUID,
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        deleted = service.forget(str(conversation_id), str(memory_id))
    except ConversationNotFound as exc:
        raise not_found(exc) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Memoria no encontrada")
    return Response(status_code=204)


# Borrar una conversación completa → 204 (también borra sus mensajes y memorias)
@router.delete("/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: UUID,
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        service.delete(str(conversation_id))
    except ConversationNotFound as exc:
        raise not_found(exc) from exc
    return Response(status_code=204)
