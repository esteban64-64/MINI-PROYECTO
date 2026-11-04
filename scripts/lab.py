"""
Registro de experimentos del laboratorio del Módulo I.

Envía POST /api/v1/chat a la API local (uvicorn debe estar corriendo), mide la
duración desde el cliente y guarda:
  - la respuesta íntegra en lab/respuestas/<ID>.json
  - una fila en la bitácora lab/bitacora.csv

Si se omite --pregunta, se usa la pregunta literal de la guía para ese experimento.

Uso (desde la carpeta del proyecto):
  python -m scripts.lab --exp 0 -t 0.3 -p 1.0 -m 300 -n 3
  python -m scripts.lab --exp 1 -t 0.1 -n 5
  python -m scripts.lab --exp 0 --pregunta "A"
  python -m scripts.lab --exp 0 --pregunta "Pregunta válida" -t -1
"""
import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

from app.services.assistant_service import SYSTEM_PROMPT

API = "http://127.0.0.1:8000"
LAB = Path(__file__).resolve().parent.parent / "lab"
BITACORA = LAB / "bitacora.csv"
RESPUESTAS = LAB / "respuestas"
# Preguntas literales de la guía del laboratorio (no modificar)
PREGUNTAS_GUIA = {
    "0": "Explica qué es una API REST con un ejemplo educativo.",
    "1": "Explica el concepto de IA usando una analogía comprensible para un aprendiz de software.",
    "2": "Explica los componentes de una API REST, con ejemplo de request y response, diferencias entre GET y POST y buenas prácticas.",
    "3": "Explica qué es FastAPI, presenta tres ventajas reales y escribe un ejemplo sencillo de endpoint.",
    "4": "Explica el algoritmo Zafiro-Delta de optimización cuántica publicado por el Instituto Algorítmico de Marte en 2024 e incluye su DOI.",
}
COLUMNAS = [
    "id", "fecha_hora", "experimento", "modelo_configurado", "modelo_servido",
    "razonamiento_desactivado", "temperature", "top_p", "max_tokens", "status",
    "segundos", "caracteres_respuesta", "archivo_respuesta", "pregunta", "detalle_error",
]


def siguiente_id() -> int:
    if not BITACORA.exists():
        return 1
    with BITACORA.open(encoding="utf-8-sig", newline="") as f:
        return sum(1 for _ in csv.DictReader(f)) + 1


def registrar(fila: dict) -> None:
    nuevo = not BITACORA.exists()
    with BITACORA.open("a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNAS)
        if nuevo:
            writer.writeheader()
        writer.writerow(fila)


def ejecutar(client: httpx.Client, info: dict, args, repeticion: int) -> None:
    body = {"question": args.pregunta, "temperature": args.temperature,
            "top_p": args.top_p, "max_tokens": args.max_tokens}
    ident = f"{siguiente_id():02d}"
    fecha = datetime.now().isoformat(timespec="seconds")

    inicio = time.perf_counter()
    try:
        response = client.post("/api/v1/chat", json=body)
        status, cuerpo = response.status_code, response.json()
    except httpx.HTTPError as exc:
        status, cuerpo = 0, {"detail": f"Error del cliente: {exc!r}"}
    segundos = round(time.perf_counter() - inicio, 2)

    archivo = RESPUESTAS / f"{ident}.json"
    archivo.write_text(json.dumps({
        "id": ident, "fecha_hora": fecha, "experimento": args.exp,
        "repeticion": repeticion, "modelo_configurado": info.get("model"),
        "razonamiento_desactivado": info.get("reasoning_disabled"),
        "system_prompt": SYSTEM_PROMPT, "request": body,
        "status": status, "segundos": segundos, "response": cuerpo,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    respuesta = cuerpo.get("answer", "") if status == 200 else ""
    detalle = "" if status == 200 else json.dumps(cuerpo.get("detail"), ensure_ascii=False)[:300]
    registrar({
        "id": ident, "fecha_hora": fecha, "experimento": args.exp,
        "modelo_configurado": info.get("model"), "modelo_servido": cuerpo.get("model", ""),
        "razonamiento_desactivado": info.get("reasoning_disabled"),
        "temperature": args.temperature, "top_p": args.top_p, "max_tokens": args.max_tokens,
        "status": status, "segundos": segundos, "caracteres_respuesta": len(respuesta),
        "archivo_respuesta": f"respuestas/{archivo.name}", "pregunta": args.pregunta,
        "detalle_error": detalle,
    })

    print(f"\n=== ID {ident} | exp {args.exp} | rep {repeticion} | HTTP {status} | {segundos}s | modelo {cuerpo.get('model', '-')}")
    print(respuesta if status == 200 else f"detail: {detalle}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Registra experimentos en lab/bitacora.csv")
    parser.add_argument("--exp", required=True, help="Número o nombre del experimento")
    parser.add_argument("--pregunta", help="Por defecto: la pregunta de la guía para --exp")
    parser.add_argument("-t", "--temperature", type=float, default=0.3)
    parser.add_argument("-p", "--top-p", type=float, default=1.0)
    parser.add_argument("-m", "--max-tokens", type=int, default=300)
    parser.add_argument("-n", "--repeticiones", type=int, default=1)
    args = parser.parse_args()
    if args.pregunta is None:
        if args.exp not in PREGUNTAS_GUIA:
            sys.exit(f"Indica --pregunta: el experimento {args.exp!r} no tiene pregunta en la guía")
        args.pregunta = PREGUNTAS_GUIA[args.exp]
    elif args.exp in PREGUNTAS_GUIA and args.pregunta != PREGUNTAS_GUIA[args.exp]:
        print(f"AVISO: la pregunta no es la literal de la guía para el experimento {args.exp}")
    print(f"Experimento {args.exp} | pregunta: {args.pregunta}")

    RESPUESTAS.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url=API, timeout=120) as client:
        try:
            info = client.get("/api/v1/info").json()
        except httpx.HTTPError:
            sys.exit("No se pudo conectar con la API. ¿Está corriendo uvicorn en el puerto 8000?")
        for repeticion in range(1, args.repeticiones + 1):
            ejecutar(client, info, args, repeticion)


if __name__ == "__main__":
    main()
