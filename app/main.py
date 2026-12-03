# ============================================================================
# Punto de entrada: Uvicorn arranca este objeto `app`
# (python -m uvicorn app.main:app --reload). Aquí se "enchufan" todas las
# rutas; Swagger (/docs) y /openapi.json se generan solos a partir de ellas (P01).
# ============================================================================
from fastapi import FastAPI
from app.api.agent import router as agent_router
from app.api.chat import router as chat_router
from app.api.conversations import router as conversations_router
from app.api.routes.health import router as health_router
from app.api.routes.info import router as info_router
from app.api.tasks import router as tasks_router

app = FastAPI(
    title="AI Knowledge Assistant",
    description="API educativa con integración LLM vía OpenRouter.",
    version="0.4.0",
    swagger_ui_parameters={"displayRequestDuration": True},
)

app.include_router(health_router)         # GET /health (P01)
app.include_router(chat_router)           # Módulo I:  POST /api/v1/chat
app.include_router(agent_router)          # Módulo III: POST /api/v1/agent/chat
app.include_router(conversations_router)  # Módulo IV: /api/v1/conversations/... (P02–P18)
app.include_router(tasks_router)          # Inspección: GET /api/v1/tasks (P17/P18)
app.include_router(info_router)           # GET /api/v1/info
