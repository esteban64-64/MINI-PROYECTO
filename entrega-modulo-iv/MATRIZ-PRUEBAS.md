# Módulo IV — Matriz de pruebas y evidencias

**Repositorio / rama:** MINI-PROYECTO · `feature/module-4-memory-guardrails`
**Modelo usado en Swagger:** `________________` (debe soportar tools)
**CONV_A:** `________________________________` · **CONV_B:** `________________________________`
**memory_id (P09):** `________________________________`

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

## 2. Matriz de ejecución

¿Gasta tokens? **Sí** = llama a OpenRouter (hacerla una sola vez). **No** = no llega al LLM.

| Caso | Comportamiento | ¿Tokens? | Esperado | HTTP observado | Evidencia | Test offline que lo cubre |
|---|---|---|---|---|---|---|
| P01 | API y OpenAPI | No | 200 / 200 | ___ | P01_health.png, P01_openapi.png | — |
| P02 | Crear conversación A | No | 201 + UUID | ___ | P02_crear_conv_a.png | `test_p02_p03_...` |
| P03 | Historial inicial | No | 200, `messages: []` | ___ | P03_historial_vacio.png | `test_p02_p03_...` |
| P04 | Primer intercambio | **Sí** | 200, `context_messages: 0` | ___ | P04_primer_turno.png | `test_p04_p05_p06_...` |
| P05 | Continuidad | **Sí** | 200, `context_messages: 2` | ___ | P05_continuidad.png | `test_p04_p05_p06_...` |
| P06 | Orden de historial | No | 4 mensajes user/assistant/user/assistant | ___ | P06_historial.png | `test_p04_p05_p06_...` |
| P07 | Reinicio persistente | No | mismos 4 mensajes tras Ctrl+C | ___ | P07_antes_reinicio.png, P07_despues_reinicio.png | `test_data_survives_a_new_repository_instance` |
| P08 | Aislamiento A/B | **Sí** | B sin mensajes de A, `context_messages: 0` | ___ | P08_conv_b.png | `test_p08_...` |
| P09 | Guardar memoria | No | 201 + memory_id | ___ | P09_memoria.png | `test_p09_p10_p11_...` |
| P10 | Consultar memoria | **Sí** (solo el POST) | memoria listada; respuesta la usa | ___ | P10_memorias.png, P10_respuesta.png | `test_p09_p10_p11_...` |
| P11 | Eliminar memoria | No | 204; GET ya no la lista | ___ | P11_delete.png, P11_get.png | `test_p09_p10_p11_...` |
| P12 | Pydantic 422 | No | 422 en `question` y `max_steps` | ___ | P12_422.png | `test_p12_...` |
| P13 | UUID no encontrado | No | 404 | ___ | P13_404.png | `test_p13_...` |
| P14 | Guardrail entrada | No | 422; historial sin cambios | ___ | P14_guardrail.png, P14_historial.png | `test_p14_...` |
| P15 | Guardrail salida (mock) | No | 502; no se guarda | ___ | pytest_modulo_iv.txt | `test_p15_...` |
| P16 | Tool lectura | **Sí** | `tools_used: ["lookup_ai_concept"]` | ___ | P16_tool.png | `test_p16_...` |
| P17 | Tool escritura sin permiso | **Sí** | tarea NO creada (`ok=false`) | ___ | P17_sin_confirmar.png | `test_p17_p18_...` |
| P18 | Tool escritura confirmada | **Sí** | tarea creada | ___ | P18_confirmada.png | `test_p17_p18_...` |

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
