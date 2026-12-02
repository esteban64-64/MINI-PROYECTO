import json

import pytest

from app.tools import functions
from app.tools.registry import execute_tool, tool_definitions


@pytest.fixture(autouse=True)
def clean_tasks():
    functions.TASKS.clear()
    yield
    functions.TASKS.clear()


def test_tool_definitions_expose_the_three_tools():
    names = {tool["function"]["name"] for tool in tool_definitions()}
    assert names == {"lookup_ai_concept", "calculate_study_hours", "create_study_task"}


def test_calculate_study_hours():
    result = execute_tool(
        "calculate_study_hours", json.dumps({"hours_per_day": 2, "days": 5}), confirm_actions=False
    )
    assert result == {"ok": True, "data": {"total_hours": 10}}


def test_lookup_known_and_unknown_concept():
    known = execute_tool("lookup_ai_concept", '{"concept": " RAG "}', confirm_actions=False)
    unknown = execute_tool("lookup_ai_concept", '{"concept": "zafiro"}', confirm_actions=False)
    assert known["data"]["found"] is True
    assert unknown["data"] == {"found": False, "concept": "zafiro", "definition": None}


@pytest.mark.parametrize(
    "name,arguments,error",
    [
        ("borrar_todo", "{}", "unknown_tool"),
        ("calculate_study_hours", "no es json", "invalid_arguments"),
        ("calculate_study_hours", '{"hours_per_day": 13, "days": 5}', "invalid_arguments"),
        ("calculate_study_hours", '{"hours_per_day": 2, "days": 5, "extra": 1}', "invalid_arguments"),
    ],
)
def test_invalid_calls_return_controlled_error(name, arguments, error):
    assert execute_tool(name, arguments, confirm_actions=True) == {"ok": False, "error": error}


def test_write_tool_requires_confirmation():
    arguments = '{"title": "Repasar RAG", "estimated_hours": 2}'

    blocked = execute_tool("create_study_task", arguments, confirm_actions=False)
    assert blocked == {"ok": False, "error": "confirmation_required"}
    assert functions.TASKS == []

    created = execute_tool("create_study_task", arguments, confirm_actions=True)
    assert created["data"]["created"] is True
    assert len(functions.TASKS) == 1
