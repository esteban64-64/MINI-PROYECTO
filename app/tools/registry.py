# ============================================================================
# CAPA: Registro de herramientas (Módulo III)
# El LLM solo PROPONE usar una herramienta; este archivo DECIDE si se ejecuta:
# valida el nombre, los argumentos y el permiso de escritura (confirm_actions).
# ============================================================================
import json
from typing import Any

from pydantic import ValidationError

from app.tools.functions import (
    lookup_ai_concept,
    calculate_study_hours,
    create_study_task,
)

from app.tools.schemas import (
    ConceptArgs,
    HoursArgs,
    TaskArgs,
)


# Lista blanca: SOLO estas herramientas existen. Cada una tiene:
# (modelo Pydantic de argumentos, función real, ¿es de escritura?, descripción para el LLM)
REGISTRY = {
    "lookup_ai_concept": (          # P16: lectura
        ConceptArgs,
        lookup_ai_concept,
        False,
        (
            "Consulta la definición de un concepto "
            "educativo de IA."
        ),
    ),

    "calculate_study_hours": (      # cálculo (horas/día × días); usado en el diagrama
        HoursArgs,
        calculate_study_hours,
        False,
        "Calcula las horas totales de estudio.",
    ),

    "create_study_task": (          # P17/P18: ESCRITURA → exige confirm_actions=true
        TaskArgs,
        create_study_task,
        True,
        (
            "Crea una tarea de estudio. "
            "Requiere confirmación explícita."
        ),
    ),
}


def tool_definitions() -> list[dict[str, Any]]:
    """Convierte el REGISTRY al formato JSON que entiende OpenRouter.

    Así el LLM sabe qué herramientas hay y qué argumentos lleva cada una.
    """
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": model.model_json_schema(),  # el esquema sale del modelo Pydantic
            },
        }
        for name, (
            model,
            _func,
            _write,
            description,
        ) in REGISTRY.items()
    ]


def execute_tool(
    name: str,
    raw_arguments: str,
    confirm_actions: bool,
) -> dict[str, Any]:
    """Ejecuta una herramienta pedida por el LLM, con 3 controles. Siempre devuelve
    {"ok": True, "data": ...} o {"ok": False, "error": ...}; nunca lanza excepción."""

    # Control 1: ¿la herramienta existe en la lista blanca?
    entry = REGISTRY.get(name)

    if entry is None:
        return {
            "ok": False,
            "error": "unknown_tool",
        }

    model, function, is_write, _description = entry

    # Control 2: ¿es de escritura y no hay permiso? → se niega SIN ejecutar (P17)
    if is_write and not confirm_actions:
        return {
            "ok": False,
            "error": "confirmation_required",
        }

    # Control 3: ¿los argumentos son JSON válido y cumplen el modelo Pydantic?
    try:
        parsed = json.loads(raw_arguments)

        args = model.model_validate(parsed)

    except (
        json.JSONDecodeError,
        ValidationError,
        ValueError,
    ):
        return {
            "ok": False,
            "error": "invalid_arguments",
        }

    # Pasó los 3 controles: se ejecuta la función real (P16, P18)
    return {
        "ok": True,
        "data": function(args),
    }
