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

app.include_router(health_router)
app.include_router(chat_router)
app.include_router(agent_router)
app.include_router(conversations_router)
app.include_router(tasks_router)
app.include_router(info_router)
