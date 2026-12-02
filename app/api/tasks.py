from fastapi import APIRouter

from app.tools import functions

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks (inspección)"])


@router.get("")
def list_tasks() -> list[dict]:
    """Solo lectura: permite verificar el efecto real de create_study_task (P17/P18).

    Las tareas viven en memoria (functions.TASKS) y se pierden al reiniciar el servidor.
    """
    return list(functions.TASKS)
