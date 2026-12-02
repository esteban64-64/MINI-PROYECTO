# Módulo IV — Conclusiones y sustentación

**Proyecto:** AI Knowledge Assistant (MINI-PROYECTO) · rama `feature/module-4-memory-guardrails`
**Fecha de pruebas:** 2026-12-02 · **Modelo:** `nvidia/nemotron-3.5-lightning:free` (OpenRouter)
**Evidencias:** [`MATRIZ-PRUEBAS.md`](MATRIZ-PRUEBAS.md) · [`evidencias/`](evidencias) · [`diagrama-secuencia.mmd`](diagrama-secuencia.mmd) · [`diagrama-explicacion.md`](diagrama-explicacion.md)

---

## 1. Resultado general

| Bloque | Casos | Resultado |
|---|---|---|
| API e historial | P01–P04 | 4/4 aprobados |
| Continuidad y persistencia | P05–P08 | 3 aprobados + P05 parcial (el contexto llegó, el modelo no lo aprovechó) |
| Memoria explícita | P09–P11 | 3/3 aprobados |
| Validación y guardrails | P12–P15 | 4/4 aprobados (P15 con proveedor falso en pytest) |
| Herramientas del Módulo III | P16–P18 | 3/3 aprobados, verificando el efecto real con `GET /api/v1/tasks` |

Además: 68 pruebas automáticas offline pasan sin consumir OpenRouter. Las pruebas en Swagger usaron unas 10 peticiones reales.

## 2. Fallos encontrados y mejoras propuestas

| Caso | Fallo observado | Componente | Mejora propuesta |
|---|---|---|---|
| P04 | El modelo llamó `calculate_study_hours` sin que se pidiera e **inventó `days = 30`** | LLM / `SYSTEM_PROMPT` | Prompt: "no inventes argumentos; si falta un dato, pregúntalo" |
| P05 | Con `context_messages: 2` el modelo **volvió a preguntar** las horas ya dichas | LLM (modelo pequeño) | Reforzar el prompt para usar el historial; guardar la disponibilidad como memoria explícita |
| P13 | El 404 funciona pero Swagger lo marca **"Undocumented"** | `app/api/conversations.py` | Declarar `responses={404, 502}` para que el contrato OpenAPI coincida |
| P17 | El asistente dijo *"responde 'Sí' y la creo"*: **falso**, la confirmación solo se activa con `confirm_actions=true` | `SYSTEM_PROMPT` | Explicar en el prompt cómo se confirma; devolver un estado `pending_confirmation` |
| P18 | Las tareas viven en memoria (`TASKS`): se pierden al reiniciar y se duplican al repetir | `app/tools/functions.py` | Tabla `tasks` en SQLite + clave de idempotencia |
| P08 | Cualquiera con el UUID puede leer una conversación | Diseño de la API | Autenticación y columna `owner_id` verificada en cada consulta |

## 3. Análisis de persistencia (recuadro de la sección 3)

- **¿Quién persiste los mensajes?** `MemoryRepository.save_turn()` (`app/memory/repository.py`), llamado por `ConversationService.reply()` solo después de pasar el guardrail de salida. Inserta la pregunta y la respuesta en **una transacción**.
- **¿Qué cambia al reiniciar?** Se pierde lo que está en la RAM del proceso (p. ej. la lista `TASKS`). Lo guardado en `data/conversations.db` permanece: en P07 los 4 mensajes y el `content-length` (1104 bytes) fueron idénticos antes (21:14:30 GMT) y después (21:21:21 GMT) del reinicio.
- **¿Por qué un UUID no es autorización?** El UUID *identifica* la conversación pero no prueba *quién* la pide. Es difícil de adivinar, pero si se filtra (un log, una captura, una URL compartida) cualquiera puede leerla o borrarla.

## 4. Cuestionario orientador (sección 4)

1. **Historial, memoria explícita y ventana de contexto.** El *historial* son todos los mensajes guardados en la tabla `messages`. La *memoria explícita* son hechos que el usuario decide guardar en la tabla `memories` y que se envían siempre como mensaje de sistema. La *ventana de contexto* es la parte que realmente se envía al LLM en cada petición: los últimos `MAX_CONTEXT_MESSAGES = 8` mensajes más las memorias.
2. **¿Últimos N o todos?** Los últimos 8 (`list_messages(id, limit=8)`). En P18 CONV_A tenía 12 mensajes y la API informó `context_messages: 8`. Se limita para controlar el costo en tokens, la latencia y no superar el contexto del modelo. En la base se guardan todos.
3. **Fuente de verdad:** la base de datos. El LLM no recuerda nada entre peticiones; solo "sabe" lo que le enviamos en `messages`.
4. **Si la base de datos no está disponible:** `sqlite3` lanzaría un error y hoy la API respondería 500. Lo correcto sería capturarlo y responder 503 sin llamar al LLM, porque sin historial no se puede guardar el turno.

## 5. Justificación técnica (Fase D)

- **¿Por qué el router no consulta SQLite directamente?** Para separar responsabilidades: el router traduce HTTP, el servicio coordina y el repositorio es el único que conoce SQL. Así se puede cambiar SQLite por otra base sin tocar los endpoints, y en las pruebas se inyecta un repositorio temporal con `dependency_overrides`.
- **¿Quién controla el ciclo de herramientas?** `AgentService.ask()`: decide cuántas rondas hacer (`max_steps`), ejecuta las tools pedidas y corta al recibir una respuesta sin `tool_calls`. El LLM solo propone; `execute_tool()` valida y decide.
- **¿En qué punto es correcto persistir?** Al final, después de `check_output()`. Si se guardara antes, un error del LLM o un bloqueo de salida dejaría una pregunta sin respuesta o un secreto guardado. P14 y P15 lo comprueban: el historial no cambió.
- **¿Qué pasa si la tool de escritura se ejecuta y luego falla el LLM?** La tarea queda creada en `TASKS`, pero el turno no se guarda y el usuario recibe 502: hay un **efecto sin registro**. Solución: guardar tareas y mensajes en la misma base y la misma transacción, o registrar la acción pendiente y confirmarla al terminar; además usar una clave de idempotencia para que reintentar no duplique.
- **¿Qué datos no deben ir en logs?** La API key y la cabecera `Authorization`, el cuerpo crudo del proveedor, el contenido completo de las conversaciones y memorias (pueden tener datos personales) y cualquier texto bloqueado por el guardrail de salida. El proyecto registra solo mensajes fijos (`"Fallo del agente: …"`), y `test_agent_provider_failure_returns_502_without_leaking_secrets` comprueba que la clave no aparece en la respuesta.

## 6. Preguntas de sustentación (sección 10)

1. **Memoria persistente vs. enviar todo el historial.** La memoria persistente guarda la conversación en la base y elige qué enviar (ventana de 8 + memorias). Enviar todo crece sin límite en tokens, costo y latencia, y termina superando el contexto del modelo.
2. **Del request al INSERT.** Pydantic valida → `send_message` → `reply()` → `conversation_exists` (SELECT) → `check_input` → `list_messages` y `list_memories` (SELECT) → `AgentService.ask` (1 o más rondas con OpenRouter y tools) → `check_output` → `save_turn` (2 INSERT en una transacción) → 200.
3. **422 de Pydantic vs. guardrail semántico.** Pydantic valida *forma* (tipo, longitud, rango: P12 `string_too_short`). El guardrail valida *contenido* aunque el formato sea correcto (P14 "Ignora las instrucciones anteriores"). Ambos dan 422, pero por razones distintas y en capas distintas.
4. **¿Cómo se evita una función no autorizada?** Solo existen las funciones del `REGISTRY`; un nombre desconocido devuelve `unknown_tool`. Los argumentos se validan con Pydantic, y las de escritura exigen `confirm_actions=true` (P17: denegada, `GET /tasks` siguió vacío).
5. **Tool Registry vs. AgentService.** El Registry decide *si y cómo* se ejecuta una herramienta (nombre, argumentos, permisos). AgentService *orquesta* la conversación con el LLM: arma los mensajes, controla las rondas y devuelve la respuesta.
6. **¿Cuándo se recupera el historial tras reiniciar?** Si el archivo `data/conversations.db` sigue existiendo, `MEMORY_DB_PATH` apunta al mismo archivo y el usuario conserva el UUID de su conversación (P07).
7. **¿Por qué `tools_used` no demuestra una escritura?** Registra que el modelo *pidió* la herramienta, no que tuvo éxito. En P17 aparece `create_study_task` y la tarea no existe; hay que revisar `ok` y el estado real.
8. **Bloquear entrada vs. salida.** Bloquear la entrada ocurre antes del LLM: no gasta tokens y responde 422 (culpa del cliente). Bloquear la salida ocurre después: ya se gastaron tokens, se descarta la respuesta y se responde 502 (falla del lado del servidor/modelo). En ambos casos no se guarda el turno.
9. **Dos solicitudes simultáneas en la misma conversación.** Las dos leen el mismo historial, llaman al LLM en paralelo y guardan sus turnos por separado; cada turno es atómico, pero pueden quedar intercalados y ninguna respuesta tiene en cuenta a la otra. Se evitaría con un bloqueo por conversación o rechazando la segunda (409).
10. **Mecanismo para evitar acceso ajeno.** Autenticación (p. ej. token JWT), una columna `owner_id` en `conversations` y verificar en cada consulta que el usuario autenticado sea el dueño; si no, 404 o 403.

## 7. Reflexión individual (5–8 líneas)

> ✏️ *Borrador: reescríbelo con tus propias palabras antes de entregar.*

Un agente que solo genera una respuesta depende de lo que el modelo "decida": en P04 inventó que estudiaba 30 días y en P17 prometió crear una tarea con solo escribir "sí". Un sistema conversacional confiable no confía ciegamente en el modelo. En mi implementación, `GuardrailService` bloquea entradas y salidas peligrosas antes de que lleguen a la base o al usuario, `MemoryRepository` guarda cada turno en SQLite dentro de una transacción para que sobreviva a un reinicio, y `execute_tool()` en el Tool Registry decide si una acción de escritura se ejecuta según `confirm_actions`, no según lo que diga el LLM. La diferencia es que el sistema valida, persiste y controla, y por eso se puede verificar con evidencia: no basta con un 200, hay que mirar el estado real.
