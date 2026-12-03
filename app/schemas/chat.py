# ============================================================================
# Contratos base del chat (Módulo I). El agente y las conversaciones heredan
# de aquí, así que estas validaciones se aplican en todas las pruebas.
# ============================================================================
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    # La pregunta: mínimo 3 caracteres. "a" → 422 string_too_short (P12)
    question: str = Field(
        ...,
        min_length=3,
        max_length=2000,
        description="Pregunta del usuario",
    )
    temperature: float = Field(default=0.3, ge=0, le=1.5)  # creatividad del modelo
    top_p: float = Field(default=1.0, gt=0, le=1)          # variedad de palabras
    max_tokens: int = Field(default=300, ge=1, le=2000)    # largo máximo de la respuesta


class ChatResponse(BaseModel):
    answer: str
    model: str  # el modelo que realmente respondió (lo informa OpenRouter)
