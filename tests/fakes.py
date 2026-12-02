from app.providers.base import LLMProviderError, LLMResult, ToolCompletion


class FakeLLMProvider:
    """Proveedor falso: registra llamadas y no consume red."""

    def __init__(self, content: str = "Respuesta simulada", error: str | None = None):
        self.content = content
        self.error = error
        self.calls: list[dict] = []

    async def generate(self, messages, temperature=0.3, top_p=1.0, max_tokens=300):
        self.calls.append(
            {
                "messages": messages,
                "temperature": temperature,
                "top_p": top_p,
                "max_tokens": max_tokens,
            }
        )
        if self.error:
            raise LLMProviderError(self.error)
        return LLMResult(content=self.content, model="fake/model")


class FakeToolProvider:
    """Devuelve respuestas guionizadas, una por ronda del agente."""

    def __init__(self, responses: list[ToolCompletion]):
        self.responses = list(responses)
        self.calls: list[list[dict]] = []

    async def complete_with_tools(self, messages, tools, temperature=0.3, top_p=1.0, max_tokens=300):
        self.calls.append(list(messages))
        return self.responses.pop(0)


def tool_call(name: str, arguments: str, call_id: str = "call_1") -> ToolCompletion:
    return ToolCompletion(
        message={
            "content": None,
            "tool_calls": [{"id": call_id, "function": {"name": name, "arguments": arguments}}],
        },
        model="fake/model",
    )


def final_answer(content: str = "Respuesta final") -> ToolCompletion:
    return ToolCompletion(message={"content": content}, model="fake/model")
