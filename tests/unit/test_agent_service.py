import json

import pytest

from app.providers.base import ToolCompletion
from app.services.agent_service import AgentExecutionError, AgentService
from app.tools import functions
from tests.fakes import FakeToolProvider, final_answer, tool_call

HOURS = '{"hours_per_day": 2, "days": 5}'


async def test_answers_directly_without_tools():
    result = await AgentService(FakeToolProvider([final_answer("Hola")])).ask("Saluda")
    assert result.answer == "Hola"
    assert result.model == "fake/model"
    assert result.tools_used == []


async def test_runs_tool_and_sends_result_back_to_the_model():
    provider = FakeToolProvider([tool_call("calculate_study_hours", HOURS), final_answer("Son 10 horas")])

    result = await AgentService(provider).ask("¿Cuántas horas?")

    assert result.answer == "Son 10 horas"
    assert result.tools_used == ["calculate_study_hours"]
    second_round = provider.calls[1]
    assert second_round[-2]["role"] == "assistant"
    assert second_round[-1]["role"] == "tool"
    assert second_round[-1]["tool_call_id"] == "call_1"
    assert json.loads(second_round[-1]["content"]) == {"ok": True, "data": {"total_hours": 10}}


async def test_write_tool_without_confirmation_informs_the_model_and_creates_nothing():
    functions.TASKS.clear()
    provider = FakeToolProvider(
        [tool_call("create_study_task", '{"title": "Repasar", "estimated_hours": 1}'), final_answer("No se creó")]
    )

    await AgentService(provider).ask("Crea una tarea", confirm_actions=False)

    assert json.loads(provider.calls[1][-1]["content"])["error"] == "confirmation_required"
    assert functions.TASKS == []


async def test_stops_at_max_steps():
    provider = FakeToolProvider([tool_call("calculate_study_hours", HOURS)] * 2)
    with pytest.raises(AgentExecutionError, match="Límite de rondas"):
        await AgentService(provider).ask("Bucle", max_steps=2)
    assert len(provider.calls) == 2


@pytest.mark.parametrize(
    "call",
    [
        "no es un dict",
        {"id": "", "function": {"name": "x", "arguments": "{}"}},
        {"id": "c1", "function": "x"},
        {"id": "c1", "function": {"name": "x", "arguments": {}}},
    ],
)
async def test_malformed_tool_call_raises_controlled_error(call):
    provider = FakeToolProvider([ToolCompletion(message={"tool_calls": [call]}, model="m")])
    with pytest.raises(AgentExecutionError):
        await AgentService(provider).ask("Pregunta")


async def test_empty_answer_by_token_limit_has_clear_message():
    empty = ToolCompletion(message={"content": None}, model="m", finish_reason="length")
    with pytest.raises(AgentExecutionError, match="agotó max_tokens"):
        await AgentService(FakeToolProvider([empty])).ask("Pregunta")
