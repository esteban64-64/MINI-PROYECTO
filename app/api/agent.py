import logging

from fastapi import APIRouter, Depends, HTTPException

from app.api.chat import build_provider
from app.providers.base import LLMProviderError
from app.schemas.agent import AgentChatRequest, AgentChatResponse
from app.services.agent_service import AgentExecutionError, AgentService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/agent", tags=["agent"])


def get_agent_service() -> AgentService:
    return AgentService(build_provider())


@router.post("/chat", response_model=AgentChatResponse)
async def chat_agent(
    request: AgentChatRequest,
    service: AgentService = Depends(get_agent_service),
) -> AgentChatResponse:
    try:
        result = await service.ask(
            question=request.question,
            temperature=request.temperature,
            top_p=request.top_p,
            max_tokens=request.max_tokens,
            confirm_actions=request.confirm_actions,
            max_steps=request.max_steps,
        )
    except (AgentExecutionError, LLMProviderError) as exc:
        logger.warning("Fallo del agente: %s", exc, exc_info=exc.__cause__)
        # Estos mensajes son fijos: nunca incluyen la API key ni el cuerpo del proveedor
        raise HTTPException(
            status_code=502,
            detail=f"No se pudo completar la ejecución del agente: {exc}",
        )

    return AgentChatResponse(
        answer=result.answer,
        model=result.model,
        tools_used=result.tools_used,
    )
