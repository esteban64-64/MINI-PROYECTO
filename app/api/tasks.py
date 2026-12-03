# ============================================================================
# Endpoint de inspección (solo lectura). Se agregó para P17/P18: la guía pide
# "verificar la ausencia de efecto, no solo el texto". Con esto se ve en
# Swagger si create_study_task creó (o no) una tarea de verdad.
# ============================================================================
from fastapi import APIRouter

from app.tools import functions

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks (inspección)"])


@router.get("")
def list_tasks() -> list[dict]:
    """Solo lectura: permite verificar el efecto real de create_study_task (P17/P18).

    Las tareas viven en memoria (functions.TASKS) y se pierden al reiniciar el servidor.
    """
    # Se devuelve una COPIA para que nadie pueda modificar la lista desde afuera
    return list(functions.TASKS)
