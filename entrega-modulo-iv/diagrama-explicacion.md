# Diagrama de secuencia — Módulo IV

**Situación:** un usuario retoma CONV_A y pregunta *"Según mi disponibilidad, ¿cuántas horas puedo estudiar durante 5 días y qué tema me recomiendas?"*.
Diagrama: [`diagrama-secuencia.mmd`](diagrama-secuencia.mmd) · imagen: `diagrama-secuencia.png`

## Fase A — Participantes reales

| Participante lógico | Archivo / clase / función real | async/sync |
|---|---|---|
| Cliente / Swagger | Swagger UI en `/docs` | — |
| Router / controlador | `app/api/conversations.py` · `send_message()` + `Depends(get_conversation_service)` | async |
| ConversationService | `app/services/conversation_service.py` · `ConversationService.reply()` | async |
| Guardrails | `app/guardrails/service.py` · `check_input()` / `check_output()` | sync |
| MemoryRepository / DB | `app/memory/repository.py` · `MemoryRepository` → SQLite `data/conversations.db` | sync |
| AgentService | `app/services/agent_service.py` · `AgentService.ask()` (controla `max_steps`) | async |
| OpenRouterProvider | `app/providers/openrouter.py` · `complete_with_tools()` → `_request()` (httpx) | async |
| Tool Registry / función | `app/tools/registry.py` · `execute_tool()` → `app/tools/functions.py` · `calculate_study_hours()` | sync |

## Fase B — Matriz de mensajes (camino normal con herramienta)

| # | Origen → destino | Método / dato enviado | Respuesta / resultado |
|---|---|---|---|
| 1 | Swagger → API | `POST /api/v1/conversations/{id}/messages` + `ConversationReplyRequest` | HTTP pendiente (422 si Pydantic falla) |
| 2 | API → ConversationService | `await reply(id, question, …, confirm_actions, max_steps)` | `(AgentResult, context_count)` |
| 3 | ConversationService → MemoryRepository | `conversation_exists(id)` → `SELECT 1 …` | `True` / `False` (→ 404) |
| 4 | ConversationService → GuardrailService | `check_input(question)` | `safe_question` / `GuardrailViolation` (→ 422) |
| 5 | ConversationService → MemoryRepository | `list_messages(id, limit=8)` y `list_memories(id)` | `history`, `facts` |
| 6 | ConversationService → AgentService | `await ask(question, history, memory_facts, …)` | `AgentResult(answer, model, tools_used)` |
| 7 | AgentService → OpenRouterProvider | `await complete_with_tools(messages, tool_definitions())` | `ToolCompletion` con `tool_calls` |
| 8 | OpenRouterProvider → OpenRouter | `POST /chat/completions` (httpx) | JSON `choices[0].message` |
| 9 | AgentService → Tool Registry | `execute_tool("calculate_study_hours", '{"hours_per_day":2,"days":5}', confirm_actions)` | `{"ok": true, "data": {"total_hours": 10}}` |
| 10 | AgentService → OpenRouterProvider | 2.ª ronda con el resultado de la tool | `ToolCompletion` con texto final |
| 11 | ConversationService → GuardrailService | `check_output(answer)` | `safe_answer` / `OutputGuardrailViolation` (→ 502) |
| 12 | ConversationService → MemoryRepository | `save_turn(id, question, answer)` → 2 INSERT en una transacción | — |
| 13 | API → Swagger | `ConversationReplyResponse` | **200** `{answer, model, tools_used, context_messages}` |

## Explicación de responsabilidades y datos por capa

El **router** (`send_message`) solo traduce HTTP: FastAPI y Pydantic validan el UUID y el cuerpo (`ConversationReplyRequest`); si el formato es inválido responde 422 sin tocar el servicio. Después convierte las excepciones del dominio en códigos HTTP: `ConversationNotFound` → 404, `GuardrailViolation` → 422, `OutputGuardrailViolation`, `AgentExecutionError` y `LLMProviderError` → 502. No consulta SQLite directamente; así el acceso a datos queda en una sola capa y puede probarse con un repositorio temporal.

**ConversationService** es el coordinador. Recibe el id y la pregunta como texto, verifica que la conversación exista, aplica el guardrail de entrada **antes** de gastar tokens, recupera los últimos 8 mensajes y las memorias explícitas, y llama al agente. Al final valida la salida y solo entonces persiste. Por eso un bloqueo o un error nunca deja turnos a medias en el historial.

**MemoryRepository** es la única clase que ejecuta SQL. Devuelve diccionarios `{role, content}` y `{memory_id, fact}`, y `save_turn` inserta pregunta y respuesta en una transacción: o se guardan las dos o ninguna. La fuente de verdad es la base de datos, no el LLM.

**AgentService** arma la lista `messages` (system, memorias, historial y pregunta) y controla el ciclo: en cada ronda llama al proveedor; si el modelo pide herramientas las ejecuta y repite, y termina cuando llega una respuesta sin `tool_calls` o al agotar `max_steps`.

**OpenRouterProvider** es el único que conoce la API key y la URL; envía JSON por HTTP y devuelve un `ToolCompletion` sin filtrar secretos hacia arriba.

**Tool Registry** decide si una herramienta puede ejecutarse: valida el nombre, los argumentos con Pydantic y el permiso de escritura (`confirm_actions`). El LLM solo *propone* llamadas; el código decide. Por eso `tools_used` no prueba que una escritura haya ocurrido.

*(≈ 280 palabras)*
