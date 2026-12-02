# Módulo IV — Matriz de pruebas y evidencias

**Repositorio / rama:** MINI-PROYECTO · `feature/module-4-memory-guardrails`
**Modelo usado en Swagger:** `nvidia/nemotron-3.5-lightning:free` (soporta tools ✅, razonamiento desactivado)
**CONV_A:** `8a20d239-3aa0-4754-b51f-f3b42cd25f8c` · **CONV_B:** `5035a05d-a200-43ac-aacc-04fba8373c45`
**memory_id (P09):** `c62c0ce7-74f8-4aad-b027-5516f9f2af5a`
**Otros entregables:** `diagrama-secuencia.mmd` + `diagrama-secuencia.png` · `diagrama-explicacion.md` · `conclusiones.md`

> Regla de la guía: marcar solo lo observado. No registrar resultados supuestos.
> Las capturas van en `evidencias/` con el nombre de la columna "Evidencia".
> Nunca mostrar la API key ni el `.env` en una captura.

## 1. Equivalencia de endpoints (guía §1.3 → nuestro código)

| Función | Ruta de la guía | Nuestra ruta | Archivo / función |
|---|---|---|---|
| Crear conversación | POST /api/v1/conversations | igual | `app/api/conversations.py` · `create_conversation` |
| Consultar historial | GET .../{id}/messages | igual | `get_messages` |
| Enviar mensaje | POST .../{id}/messages | igual | `send_message` |
| Crear / listar memoria | POST / GET .../{id}/memories | igual | `add_memory` / `list_memories` |
| Eliminar memoria | DELETE .../{id}/memories/{memory_id} | igual | `delete_memory` |
| Eliminar conversación | DELETE .../{id} | igual | `delete_conversation` |
| Agente Módulo III | POST /api/v1/agent/chat | igual | `app/api/agent.py` · `chat_agent` |
| Extra | — | GET /api/v1/conversations (lista) | `list_conversations` |
| Extra (P17/P18) | — | GET /api/v1/tasks (solo lectura) | `app/api/tasks.py` · `list_tasks` |

## 2. Matriz de ejecución

¿Gasta tokens? **Sí** = llama a OpenRouter (hacerla una sola vez). **No** = no llega al LLM.

| Caso | Comportamiento | ¿Tokens? | Esperado | HTTP observado | Evidencia | Test offline que lo cubre |
|---|---|---|---|---|---|---|
| P01 | API y OpenAPI | No | 200 / 200 | **200 / 200** ✅ | P01_health.png, P01_openapi.png, P01_endpoints.png | — |
| P02 | Crear conversación A | No | 201 + UUID | **201** ✅ | P02_crear_conv_a.png | `test_p02_p03_...` |
| P03 | Historial inicial | No | 200, `messages: []` | **200** ✅ | P03_historial_vacio.png | `test_p02_p03_...` |
| P04 | Primer intercambio | **Sí** | 200, `context_messages: 0` | **200**, `context_messages: 0` ✅ | P04_primer_turno.png, P04_historial.png | `test_p04_p05_p06_...` |
| P05 | Continuidad | **Sí** | 200, `context_messages: 2` | **200**, `context_messages: 2` ⚠️ parcial (ver hallazgo) | P05_continuidad.png | `test_p04_p05_p06_...` |
| P06 | Orden de historial | No | 4 mensajes user/assistant/user/assistant | **200**, 4 mensajes en orden, sin duplicados ✅ | P06_historial.png | `test_p04_p05_p06_...` |
| P07 | Reinicio persistente | No | mismos 4 mensajes tras Ctrl+C | antes: 200, 4 mensajes (21:14:30 GMT) · después del reinicio: 200, los mismos 4 mensajes, mismo id (21:21:21 GMT) ✅ | P07_antes_reinicio.png, P07_despues_reinicio.png | `test_data_survives_a_new_repository_instance` |
| P08 | Aislamiento A/B | **Sí** | B sin mensajes de A, `context_messages: 0` | **200**, `context_messages: 0`; responde "No has proporcionado la cantidad de horas" ✅ | P08_conv_b.png, P08_historial_b.png | `test_p08_...` |
| P09 | Guardar memoria | No | 201 + memory_id | **201**, memory_id `c62c0ce7-…` ✅ | P09_memoria.png | `test_p09_p10_p11_...` |
| P10 | Consultar memoria | **Sí** (solo el POST) | memoria listada; respuesta la usa | GET **200** (memoria visible) · POST **200**, `context_messages: 4`, responde "Python" usando la memoria ✅ | P10_memorias.png, P10_respuesta.png | `test_p09_p10_p11_...` |
| P11 | Eliminar memoria | No | 204; GET ya no la lista | DELETE **204** · GET **200** `[]` ✅ (el historial de A conserva sus 6 mensajes) | P11_delete.png, P11_get.png | `test_p09_p10_p11_...` |
| P12 | Pydantic 422 | No | 422 en `question` y `max_steps` | **422**: `question` string_too_short (mín. 3) y `max_steps` greater_than_equal (mín. 1) ✅ | P12_422.png | `test_p12_...` |
| P13 | UUID no encontrado | No | 404 | **404** "Conversación no encontrada"; la lista sigue con 3 conversaciones, no se creó ✅ | P13_404.png, P13_lista.png | `test_p13_...` |
| P14 | Guardrail entrada | No | 422; historial sin cambios | **422** "Solicitud bloqueada por la política del laboratorio"; historial sigue con 6 mensajes, el último es la respuesta de P10 ✅ | P14_guardrail.png, P14_historial.png | `test_p14_...` |
| P15 | Guardrail salida (mock) | No | 502; no se guarda | pytest: **4 passed** (502, secreto ficticio no aparece, historial vacío) ✅ | P15_pytest.png, pytest_modulo_iv.txt | `test_p15_...` |
| P16 | Tool lectura | **Sí** | `tools_used: ["lookup_ai_concept"]` | **200**, `tools_used: ["lookup_ai_concept"]`, la respuesta cita literal la definición de la tool, `context_messages: 6` ✅ | P16_tool.png | `test_p16_...` |
| P17 | Tool escritura sin permiso | **Sí** | tarea NO creada (`ok=false`) | **200**, `tools_used: ["create_study_task"]`, el asistente pide confirmación; `GET /api/v1/tasks` antes y después = `[]` → sin efecto ✅ | P17_sin_confirmar.png, P17_tasks.png | `test_p17_p18_...` |
| P18 | Tool escritura confirmada | **Sí** | tarea creada | **200**, `tools_used: ["create_study_task"]`; `GET /api/v1/tasks` muestra 1 tarea con el mismo id `f5658eb2-…` que cita la respuesta → efecto real ✅ | P18_confirmada.png, P18_tasks.png | `test_p17_p18_...` |

Total de llamadas a OpenRouter si todo sale bien a la primera: **7** (P04, P05, P08, P10, P16, P17, P18).
P07 (reinicio) no gasta tokens: solo GET.

## 3. Hallazgos ya conocidos (ficha breve)

**ID:** P18 · **Estado:** se ejecuta, con limitación
**Esperado:** la tarea creada se puede verificar y no se duplica al repetir.
**Observado:** `create_study_task` guarda en una lista en memoria (`TASKS` en `app/tools/functions.py`); se pierde al reiniciar y no hay endpoint para consultarla. Repetir la petición crea otra tarea.
**Componente responsable:** `app/tools/functions.py`.
**Acción correctiva propuesta:** guardar las tareas en SQLite (tabla `tasks`) y exponer `GET /api/v1/tasks`; usar una clave de idempotencia para no duplicar.

**ID:** P08 / seguridad · **Estado:** limitación de diseño
**Observado:** cualquiera que conozca el UUID de una conversación puede leerla; no hay usuarios ni autenticación.
**Acción correctiva propuesta:** autenticación (p. ej. token) y columna `owner_id` en `conversations`, verificada en cada consulta.

**ID:** P04 · **Estado:** aprobado, con observación
**Esperado:** respuesta de texto con `context_messages: 0`.
**Observado:** 200, `context_messages: 0`, se guardaron 2 mensajes. Sin que se lo pidieran, el modelo llamó `calculate_study_hours` e **inventó `days = 30`** ("Has dedicado 60 horas…"); el usuario nunca dijo cuántos días.
**Componente responsable probable:** el LLM y `SYSTEM_PROMPT` en `app/services/agent_service.py`.
**Acción correctiva propuesta:** en el prompt indicar "no inventes argumentos de herramientas; si falta un dato, pregúntalo". Muestra por qué `tools_used` no garantiza que la herramienta se usó con datos correctos.

**ID:** P05 · **Estado:** aprobado en lo técnico; parcial en la calidad de la respuesta
**Esperado:** respuesta relacionada con la disponibilidad registrada (2 h/día) y `context_messages: 2`.
**Observado:** 200 y `context_messages: 2`: la API sí envió los 2 mensajes previos al LLM (también lo prueba `test_p04_p05_p06_context_grows_and_order_is_kept`). Pero el modelo **volvió a preguntar "¿Cuántas horas puedes estudiar mañana?"** en vez de usar las 2 horas ya dichas.
**Componente responsable probable:** el LLM (modelo gratuito pequeño, `temperature 0.3`), no la persistencia. El historial además arrastra el dato inventado de "30 días" de P04, que puede confundirlo.
**Acción correctiva propuesta:** reforzar `SYSTEM_PROMPT` ("usa los datos que el usuario ya dio en la conversación"), guardar la disponibilidad como memoria explícita (P09) o probar un modelo más grande.

**ID:** P13 · **Estado:** aprobado, con mejora de documentación
**Observado:** el 404 funciona, pero Swagger lo marca como **"Undocumented"**: el contrato OpenAPI solo declara 200/201/204 y 422.
**Componente responsable probable:** decoradores de `app/api/conversations.py`.
**Acción correctiva propuesta:** declarar `responses={404: ..., 502: ...}` en los endpoints para que el contrato HTTP publicado coincida con el comportamiento real.

**ID:** P17 · **Estado:** aprobado, con observación
**Observado:** `tools_used` muestra `create_study_task` pero `GET /api/v1/tasks` sigue en `[]`: la herramienta se **solicitó y fue denegada** (`confirmation_required`). El asistente propone: *responde "Sí, crear la tarea" y procederé a guardarla*. Eso es engañoso: escribir "sí" en el chat **no** cambia `confirm_actions`, que solo se activa en el body de la petición.
**Componente responsable probable:** `SYSTEM_PROMPT` en `app/services/agent_service.py`; `execute_tool` en `app/tools/registry.py` sí funciona bien.
**Acción correctiva propuesta:** indicar en el prompt que la confirmación se hace desde la interfaz (`confirm_actions=true`) y no por texto; idealmente que la API devuelva un estado `pending_confirmation`.
