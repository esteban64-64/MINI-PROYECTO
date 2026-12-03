# ============================================================================
# Argumentos permitidos de cada herramienta (Módulo III). Si el LLM manda
# argumentos que no cumplen estas reglas → execute_tool responde "invalid_arguments".
# ============================================================================
from pydantic import BaseModel, ConfigDict, Field


class StrictArgs(BaseModel):
    # extra="forbid": rechaza campos que no estén definidos (el LLM no puede inventar parámetros)
    model_config = ConfigDict(
        extra="forbid"
    )


class ConceptArgs(StrictArgs):
    """lookup_ai_concept: el concepto a buscar (p. ej. "rag")."""
    concept: str = Field(
        min_length=2,
        max_length=80,
    )


class HoursArgs(StrictArgs):
    """calculate_study_hours: horas por día (0–12] y días (1–31)."""
    hours_per_day: float = Field(
        gt=0,
        le=12,
    )

    days: int = Field(
        ge=1,
        le=31,
    )


class TaskArgs(StrictArgs):
    """create_study_task: título de la tarea y horas estimadas (0–40]."""
    title: str = Field(
        min_length=3,
        max_length=120,
    )

    estimated_hours: float = Field(
        gt=0,
        le=40,
    )
