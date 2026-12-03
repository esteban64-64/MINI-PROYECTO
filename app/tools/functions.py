# ============================================================================
# Las herramientas reales (Módulo III). Son funciones Python normales:
# el LLM no las ejecuta, solo las pide; las ejecuta execute_tool() del registro.
# ============================================================================
from uuid import uuid4

from app.tools.schemas import (
    ConceptArgs,
    HoursArgs,
    TaskArgs,
)


# "Base de conocimiento" fija que consulta lookup_ai_concept.
# En P16 la respuesta del LLM citó literalmente la definición de "rag".
CONCEPTS = {
    "rag": (
        "RAG combina recuperación de información "
        "con generación de texto."
    ),
    "embedding": (
        "Un embedding representa información "
        "mediante un vector numérico."
    ),
    "function calling": (
        "Function Calling permite al modelo "
        "solicitar la ejecución de funciones externas."
    ),
    "fastapi": (
        "FastAPI es un framework de Python "
        "para construir APIs con tipado y validación."
    ),
}


# Almacenamiento temporal para el laboratorio.
# Se pierde al reiniciar el proceso.
# (Se puede ver con GET /api/v1/tasks — P17/P18)
TASKS: list[dict] = []


def lookup_ai_concept(
    args: ConceptArgs,
) -> dict:
    """LECTURA (P16): busca la definición de un concepto. No modifica nada."""
    key = args.concept.strip().lower()

    definition = CONCEPTS.get(key)

    return {
        "found": definition is not None,
        "concept": key,
        "definition": definition,
    }


def calculate_study_hours(
    args: HoursArgs,
) -> dict:
    """CÁLCULO (diagrama de secuencia): horas por día × días. Ej.: 2 × 5 = 10."""
    total = (
        args.hours_per_day * args.days
    )

    return {
        "total_hours": round(total, 2)
    }


def create_study_task(
    args: TaskArgs,
) -> dict:
    """ESCRITURA (P18): agrega una tarea a TASKS. Solo llega aquí si confirm_actions=true."""
    item = {
        "id": str(uuid4()),
        "title": args.title,
        "estimated_hours": args.estimated_hours,
    }

    TASKS.append(item)  # ← este es el "efecto real" que P17 verifica que NO ocurra

    return {
        "created": True,
        "task": item,
    }
