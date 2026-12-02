import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from app.api.agent import get_agent_service
from app.main import app
from app.providers.openrouter import OpenRouterProvider
from app.services.agent_service import AgentService
from tests.fakes import FakeToolProvider, final_answer, tool_call

API_KEY = "sk-test-secret"
URL = "/api/v1/agent/chat"
HOURS = '{"hours_per_day": 2, "days": 5}'


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


def override(provider):
    app.dependency_overrides[get_agent_service] = lambda: AgentService(provider)


async def test_agent_returns_answer_and_tools_used(client):
    override(FakeToolProvider([tool_call("calculate_study_hours", HOURS), final_answer("10 horas")]))
    response = await client.post(URL, json={"question": "¿Cuántas horas estudiaré?"})
    assert response.status_code == 200
    assert response.json() == {
        "answer": "10 horas",
        "model": "fake/model",
        "tools_used": ["calculate_study_hours"],
    }


@pytest.mark.parametrize(
    "body",
    [
        {"question": "A"},
        {"question": "Pregunta válida", "max_steps": 6},
        {"question": "Pregunta válida", "max_steps": 0},
    ],
)
async def test_agent_invalid_body_returns_422_without_calling_provider(client, body):
    provider = FakeToolProvider([])
    override(provider)
    response = await client.post(URL, json=body)
    assert response.status_code == 422
    assert provider.calls == []


async def test_agent_step_limit_returns_502(client):
    override(FakeToolProvider([tool_call("calculate_study_hours", HOURS)]))
    response = await client.post(URL, json={"question": "Pregunta válida", "max_steps": 1})
    assert response.status_code == 502
    assert "Límite de rondas" in response.json()["detail"]


async def test_agent_provider_failure_returns_502_without_leaking_secrets(client):
    provider = OpenRouterProvider(
        api_key=API_KEY,
        model="test/model",
        base_url="https://openrouter.test/api/v1",
        transport=httpx.MockTransport(
            lambda r: httpx.Response(429, json={"error": "rate limited", "echo": API_KEY})
        ),
    )
    override(provider)
    response = await client.post(URL, json={"question": "Pregunta válida"})
    assert response.status_code == 502
    assert API_KEY not in response.text
    assert "rate limited" not in response.text
