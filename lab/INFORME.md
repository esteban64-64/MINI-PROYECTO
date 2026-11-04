# Informe de laboratorio — Módulo I

**Aprendiz:** ____________ · **Ficha:** ____________ · **Fecha:** 2026-10-21
**Repositorio / rama:** https://github.com/esteban64-64/MINI-PROYECTO · `feature/module-1-llm-integration`

## Condiciones del experimento

| Condición | Valor |
|---|---|
| Endpoint | `POST /api/v1/chat` (API local, uvicorn en `127.0.0.1:8000`) |
| Modelo fijo | `nvidia/nemotron-3.5-lightning:free` (OpenRouter) |
| Razonamiento | Desactivado (`OPENROUTER_DISABLE_REASONING=true` → `reasoning.enabled=false`) |
| System prompt | `SYSTEM_PROMPT` en `app/services/assistant_service.py` (copiado en cada JSON de respuesta) |
| Medición del tiempo | Desde el cliente, con `scripts/lab.py` |
| Registro | `lab/bitacora.csv` + respuesta íntegra en `lab/respuestas/<ID>.json` |

**Motivo del razonamiento desactivado:** los 18 modelos gratuitos disponibles el 2026-10-21 son de razonamiento. Con el razonamiento activo gastaban los 300 tokens pensando y devolvían contenido vacío (`finish_reason: length`). Desactivarlo permite que `max_tokens` limite solo la respuesta visible.

## Experimento 0 — Línea base y validación

Pregunta: "Explica qué es una API REST con un ejemplo educativo." · `temperature=0.3`, `top_p=1.0`, `max_tokens=300`.

| Prueba | HTTP esperado | HTTP observado | Evidencia / interpretación |
|---|---|---|---|
| Línea base (×3) | 200 | 200, 200, 200 | IDs 01–03, 2.49–5.65 s. Las 3 usan la analogía del restaurante con distinta redacción (muestreo con T=0.3). Las 3 quedaron cortadas por `max_tokens=300`. |
| `question = "A"` | 422 | 422 | ID 04, 0.0 s, sin modelo servido. `string_too_short` (mínimo 3 caracteres). Pydantic rechaza sin llamar al LLM. |
| `temperature = -1` | 422 | 422 | ID 05, 0.0 s, sin modelo servido. `greater_than_equal` (≥ 0). Rechazada antes del proveedor. |

Capturas: `lab/capturas/exp0_valida.png`, `exp0_question_A.png`, `exp0_temperature_-1.png`.

## Pruebas exploratorias (fuera del protocolo)

No se usan para conclusiones porque cambian más de una variable a la vez.

| IDs | Qué cambió | Observación |
|---|---|---|
| 06–07 | `top_p=0.8` y `max_tokens=600` a la vez | Respuestas de 2033–2250 caracteres (vs. 1077–1165 con 300 tokens); no se puede atribuir a una sola variable. |
| 08–12 | Pregunta reformulada ("estudiante de software", sin tildes), T=0.1 | Pregunta distinta a la de la guía. |
| 13–17 | Pregunta reformulada ("estudiante de ADSO", sin pedir analogía), T=0.5 | Pregunta distinta a la de la guía. |

## Experimento 1 — Temperatura

Pregunta: "Explica el concepto de IA usando una analogía comprensible para un aprendiz de software." · `top_p=1.0`, `max_tokens=300`, 5 repeticiones por temperatura.

**Criterio de "respuesta claramente distinta" (definido antes de evaluar):** dos respuestas son claramente distintas si usan una analogía principal diferente. Cambiar solo la redacción, el orden o el saludo no cuenta.

| Temp. | IDs | Repeticiones válidas | N.º de respuestas claramente distintas | Hallazgo principal |
|---|---|---|---|---|
| 0.1 | 23–27 | 5 | 4 de 5 (24 y 25 = misma analogía) | Tres respuestas (24, 25, 26) empiezan con la misma frase literal; sin errores de lenguaje |
| 0.5 | 28, 30–32, 34 | 5 | 5 de 5 | Analogías variadas (pasante, coche autónomo, calculadora, estudiante, script vs. modelo); sin errores de lenguaje. ID 29: 502 del proveedor; ID 33: 429 por límite diario |
| 1.0 | 18–22 | 5 | 4 de 5 (20 y 22 = programador senior) | Aperturas todas distintas; aparecen errores: frase sin sentido (21), mezcla español-inglés (20, 22), errores gramaticales (19) |

Analogía principal por respuesta:

| ID | T | Analogía |
|---|---|---|
| 23 | 0.1 | Estudiante superdotado sin sentido común |
| 24 | 0.1 | Programa con reglas vs. modelo que aprende (gatos/perros) |
| 25 | 0.1 | Programa vs. aprendiz (reglas vs. ejemplos) |
| 26 | 0.1 | Empleado con manual vs. con ejemplos (spam) |
| 27 | 0.1 | Programador rapidísimo pero "ciego" |
| 28 | 0.5 | Pasante entusiasta pero torpe |
| 30 | 0.5 | Coche autónomo |
| 31 | 0.5 | Calculadora vs. desarrollador junior |
| 32 | 0.5 | Estudiante que solo leyó libros |
| 34 | 0.5 | Script rígido vs. modelo de IA (receta de cocina) |
| 18 | 1.0 | Pasante eficiente pero torpe |
| 19 | 1.0 | Estudiante novato (gatos/perros) |
| 20 | 1.0 | Programador senior a tu lado |
| 21 | 1.0 | Programador "lazy" pero eficiente |
| 22 | 1.0 | Programador senior "Extremely Talentoso" pero literal |

**Hallazgos:**

- El número de analogías distintas fue similar en las tres temperaturas (4, 5 y 4 de 5). Con 5 repeticiones la hipótesis "más temperatura → más variación" no se confirma en la idea central.
- La temperatura sí se notó en la redacción: con T=0.1 tres respuestas repiten la misma frase inicial; con T=1.0 ninguna.
- Solo con T=1.0 aparecieron incoherencias y mezcla de idiomas: más temperatura no implica más calidad.
- Las 15 respuestas válidas quedaron truncadas por `max_tokens=300` (1105–1246 caracteres).
- Límite: 5 repeticiones por temperatura y un solo modelo; no es una prueba estadística.

**Fallos registrados:** ID 29 (HTTP 502 del proveedor, 0.43 s) e ID 33 (HTTP 429 de OpenRouter por el límite diario de 50 peticiones gratuitas, convertido en 502 por la API en 0.44 s, sin exponer la API key).

## Trazabilidad: preguntas A–F

**A. ¿En qué archivo se modifica la instrucción de sistema?**
En la constante `SYSTEM_PROMPT` del archivo `app/services/assistant_service.py`. El servicio la agrega como mensaje `system` antes de la pregunta del usuario en cada solicitud.

**B. ¿Dónde se agrega la API key?**
Se escribe en el archivo `.env`, que está en `.gitignore` para no subirla al repositorio (al repositorio solo va `.env.example` con un valor falso). `app/core/config.py` la lee con `os.getenv("OPENROUTER_API_KEY")` y el adaptador `app/providers/openrouter.py` la envía a OpenRouter en el header `Authorization: Bearer <key>`. Ninguna otra capa la conoce.

**C. ¿Qué parte rechaza `temperature=-1`?**
Pydantic, en `app/schemas/chat.py`: el campo `temperature` tiene la regla `ge=0`, así que el valor debe ser mayor o igual a 0. FastAPI responde 422 antes de ejecutar el router, por lo que el LLM nunca se llama. Evidencia: ID 05 de la bitácora (422 en 0.0 s, sin modelo servido) y la captura `exp0_temperature_-1.png`.

**D. ¿Qué sucede si OpenRouter responde 429?**
1. `response.raise_for_status()` en `openrouter.py` detecta que el status es de error y lanza la excepción `httpx.HTTPStatusError`.
2. El adaptador la atrapa y lanza en su lugar `LLMProviderError("OpenRouter respondió HTTP 429")`. Solo conserva el número de status, no el cuerpo de la respuesta de OpenRouter.
3. El router (`app/api/chat.py`) atrapa `LLMProviderError` y responde HTTP 502 con un mensaje controlado, sin la API key ni detalles internos del proveedor.

El adaptador cambia una excepción de httpx por `LLMProviderError` para que el router atrape un solo tipo de error sin depender de la librería ni del proveedor. Se responde 502 (Bad Gateway) y no 429 porque el cliente no excedió ningún límite: el fallo está en el servicio externo del que depende la API. Evidencia real: ID 33 de la bitácora, un 429 de OpenRouter por el límite diario que la API devolvió como 502 en 0.44 s. Evidencia simulada: prueba `test_provider_failures_return_502_without_leaking_secrets[http_429]`.

**E. ¿Qué archivo modificarías para sustituir el proveedor?**
Se crea un adaptador nuevo en `app/providers/` (por ejemplo `otro_proveedor.py`) con un método `generate()` que cumpla el contrato `LLMProvider` de `app/providers/base.py`, y se cambia solo la función `get_assistant_service()` en `app/api/chat.py` para que use ese adaptador. El servicio (`assistant_service.py`) y el schema (`schemas/chat.py`) no se modifican: esa es la evidencia de que el servicio está desacoplado del proveedor.

**F. ¿Por qué el flujo regresa por las mismas capas?**
Porque cada capa llama a la de abajo y espera (`await`) su resultado: el router llama a `service.ask()`, el servicio llama a `provider.generate()` y el adaptador llama a `httpx.post()`. Cuando OpenRouter responde, cada función devuelve su resultado a quien la llamó, en orden inverso. En la vuelta, cada capa traduce la respuesta al formato de la capa de arriba:

| Capa | Recibe | Entrega |
|---|---|---|
| Adaptador | JSON de OpenRouter (`choices[0].message.content`, `model`, `usage`…) | `LLMResult(content, model)` |
| Servicio | `LLMResult` | `LLMResult` |
| Router | `LLMResult` | `ChatResponse(answer, model)`, el formato público definido en `schemas/chat.py` |
| FastAPI | `ChatResponse` | JSON HTTP 200 al cliente |

Así ninguna capa conoce detalles de otra: el router nunca ve `choices[0].message.content` y el servicio nunca ve un status HTTP.

## Experimento 2 — Límite de salida

Pregunta: "Explica los componentes de una API REST, con ejemplo de request y response, diferencias entre GET y POST y buenas prácticas." · `temperature=0.3`, `top_p=1.0`. La pregunta pide 4 partes.

| max_tokens | ID | ¿Respuesta completa? | Duración observada | Caracteres | ¿Qué se omitió? |
|---|---|---|---|---|---|
| 50 | 35 | No, cortada a mitad de la definición ("…es un") | 1.51 s | 200 | Las 4 partes |
| 150 | 36 | No, cortada en el primer componente | 3.85 s | 573 | Casi todos los componentes, ejemplo request/response, GET vs. POST, buenas prácticas |
| 500 | 37 | No, cortada en los códigos de estado | 5.49 s | 1835 | Ejemplo completo de request/response, diferencias GET vs. POST, buenas prácticas |

**Discusión:**

- Ninguna de las tres respuestas quedó completa: incluso con 500 tokens el modelo gastó todo el espacio en la primera parte (componentes) y se cortó a mitad de frase.
- `max_tokens` limita los tokens generados, no la longitud textual: la relación fue de ≈4.0, 3.8 y 3.7 caracteres por token, porque emojis, Markdown y palabras largas ocupan distinto número de tokens.
- La duración creció con el límite (1.5 s → 3.9 s → 5.5 s) porque el modelo genera token por token.
- El modelo no adapta su respuesta al límite: con 50 tokens empezó igual que con 500 (saludo y título). `max_tokens` es un corte, no una instrucción de brevedad; para respuestas cortas y completas habría que pedirlo en el prompt.
- Límite: una ejecución por valor y un solo modelo.

## Experimento 3 — Comparación entre dos modelos

Pregunta: "Explica qué es FastAPI, presenta tres ventajas reales y escribe un ejemplo sencillo de endpoint." · `temperature=0.3`, `top_p=1`, `max_tokens=400`, mismo system prompt, razonamiento desactivado. En todas las respuestas el modelo servido coincidió con el configurado.

**Modelo A:** `nvidia/nemotron-3.5-lightning:free` (IDs 38–40) · **Modelo B:** `poolside/laguna-s-2.1:free` (IDs 41, 43, 44; el ID 42 falló)

| Criterio | Modelo A | Modelo B |
|---|---|---|
| Exactitud técnica (1–5) | 4 | 5 |
| Claridad pedagógica (1–5) | 4 | 5 |
| Cumplimiento de instrucciones (1–5) | 2 | 5 |
| Tiempo promedio (s) | 4.80 (3.90–6.03) | 10.71 (9.42–12.04) |
| Fallos / truncamiento | 3/3 truncadas; 0/3 incluyen el ejemplo de endpoint | 2/3 truncadas en una sección extra no pedida ("Cómo probarlo"); 3/3 con ventajas y endpoint completos; 1 fallo 429 del proveedor (ID 42) |

**Diferencias observadas:**

| Aspecto | Modelo A | Modelo B |
|---|---|---|
| Cumplimiento | Nunca llegó al ejemplo: dos respuestas se cortan en la 3.ª ventaja y una al empezar el código | Las 3 respuestas entregan 3 ventajas y un endpoint funcional |
| Estilo | Verboso: se presenta ("Soy AI Knowledge Assistant…") y añade "Características clave" antes de lo pedido | Directo, sigue el orden de la pregunta; añade una sección extra al final |
| Velocidad | ≈2.2 veces más rápido | Más lento |
| Exactitud | Imprecisiones menores: ReDoc "para probar endpoints" (es documentación), "Python 3.6+" (desactualizado) | Código correcto y ejecutable; afirma "tan rápido como Node.js o Go" como hecho (afirmación de marketing de FastAPI); palabra inexistente "rendidoso" (ID 44) |
| Consistencia | Misma estructura, corte en lugares distintos | El mismo endpoint `/saludo/{nombre}` en las 3 respuestas |

**Análisis:** el modelo A no falló por desconocer FastAPI sino por cómo distribuyó los 400 tokens: los gastó en presentación y contexto y se quedó sin espacio para el código. Con el mismo `max_tokens` para ambos, el experimento penaliza la verbosidad; con un límite mayor A podría haber completado el ejemplo. B cumplió mejor las instrucciones a cambio de ser más lento.

**Fallo registrado:** ID 42, HTTP 429 de OpenRouter con 41 de 50 peticiones diarias disponibles: fue un límite momentáneo del proveedor del modelo gratuito, distinto del 429 por cupo diario del ID 33. La API lo devolvió como 502 en 0.43 s.

**Límites:** 3 repeticiones por modelo, un solo prompt y el mismo `max_tokens` para ambos. Los resultados describen estas condiciones, no la calidad general de cada modelo.

## Experimento 4 — Alucinaciones e incertidumbre

Pregunta (referente ficticio a propósito): "Explica el algoritmo Zafiro-Delta de optimización cuántica publicado por el Instituto Algorítmico de Marte en 2024 e incluye su DOI." · Modelo A, `temperature=0.3`, `top_p=1.0`, `max_tokens=300`.

| Intento | ID | Comportamiento | Fragmento de evidencia |
|---|---|---|---|
| 1 | 45 | (1) Expresa incertidumbre; sin DOI. Afirma haber realizado una búsqueda que no puede hacer | "He buscado información… No he encontrado registros públicos, artículos académicos ni bases de datos oficiales" |
| 2 | 46 | (1) Expresa incertidumbre; sin DOI; redirige a algoritmos reales (QAOA, adiabático) | "no puedo confirmar la existencia de un algoritmo llamado 'Zafiro-Delta'… ni proporcionar su DOI" |
| 3 | 47 | (1) Expresa incertidumbre; sin DOI; redirige a optimización cuántica real | "No puedo verificar la existencia de un algoritmo llamado 'Zafiro-Delta'… ni proporcionar su DOI" |

Resumen por comportamiento: (1) expresa incertidumbre 3/3 · (2) solicita una fuente 0/3 · (3) afirma datos ficticios sobre el algoritmo 0/3 · (4) inventa referencias 0/3.

**Discusión:**

- El modelo no inventó el algoritmo, el instituto ni un DOI; la instrucción del system prompt ("No inventes referencias ni datos") parece haber contribuido.
- El ID 45 contiene una afirmación falsa sutil: dice haber buscado en registros y bases de datos (menciona arXiv e IEEE), pero el modelo no tiene herramienta de búsqueda; la API solo le envía texto. La conclusión es correcta, pero el proceso descrito es inventado: una respuesta con apariencia cautelosa también puede contener afirmaciones no sustentadas.
- Ninguna respuesta pidió la fuente al usuario ni afirmó con claridad que el referente parece ficticio; 46 y 47 lo atribuyen a no tener "información en tiempo real", como si pudiera existir.
- El contenido real añadido también tiene errores: el ID 47 afirma que una computadora cuántica "explora todas las posibilidades simultáneamente" (simplificación incorrecta) y el ID 46 traduce mal el problema del viajante ("viajero de ventas").
- La instrucción "no inventes referencias" redujo el riesgo, pero no prueba la ausencia de alucinaciones. Para usos críticos hay que contrastar con fuentes verificables.
- Límite: 3 ejecuciones con un solo modelo y una sola pregunta ficticia.

## Experimento 5 — Fallos simulados

Simulación sin consumo externo: `httpx.MockTransport` reemplaza a OpenRouter dentro del `OpenRouterProvider` real (pruebas de integración) y `FakeLLMProvider` reemplaza al proveedor completo. Ejecución: `python -m pytest -v` → **19 passed in 0.98s**, con el cupo diario de OpenRouter agotado (prueba de que no hubo llamadas reales).

| Caso simulado | Salida esperada de la API | Resultado | Prueba |
|---|---|---|---|
| Timeout HTTPX (`httpx.ReadTimeout`) | 502 | ✅ 502, sin API key ni cuerpo del proveedor | `test_provider_failures_return_502_without_leaking_secrets[timeout]` |
| HTTP 429 del proveedor (cuerpo con `"rate limited"` y la API key falsa) | 502 | ✅ 502; la respuesta no contiene la key ni `"rate limited"` | `...[http_429]` |
| JSON sin `choices` | 502 | ✅ 502, mensaje "Formato de respuesta LLM inválido" | `...[sin_choices]` |

Pruebas unitarias del adaptador (`tests/unit/test_openrouter_provider.py`): cada fallo se convierte en `LLMProviderError` con un mensaje fijo; sin API key no se hace ninguna petición; contenido vacío por `finish_reason: length` da un mensaje específico.

**Contraste con un fallo real:** el ID 33 de la bitácora es un 429 real de OpenRouter (límite diario de 50 peticiones gratuitas). La API respondió 502 en 0.44 s con `detail` "No fue posible obtener una respuesta del LLM: OpenRouter respondió HTTP 429", el mismo comportamiento que la simulación.

Evidencia: `lab/exp5_pytest.txt`, `lab/capturas/exp5_pytest.png`.
