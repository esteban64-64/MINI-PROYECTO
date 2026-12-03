# ============================================================================
# CAPA: Guardrails (Módulo IV)
# Revisa el CONTENIDO (no el formato, eso lo hace Pydantic):
#   - check_input:  antes del LLM  → bloquea instrucciones peligrosas (P14 → 422)
#   - check_output: después del LLM → bloquea secretos en la respuesta (P15 → 502)
# ============================================================================
import re


class GuardrailViolation(Exception):
    """La entrada del usuario viola la política (→ HTTP 422)."""


class OutputGuardrailViolation(GuardrailViolation):
    """La respuesta del modelo viola la política (→ HTTP 502)."""


class GuardrailService:
    """
    Controles deterministas con fines educativos.
    No sustituyen una moderación de seguridad avanzada.
    """

    MAX_INPUT_LENGTH = 2000

    # Frases prohibidas en la entrada (expresiones regulares, sin distinguir mayúsculas)
    _injection_patterns = (
        re.compile(r"\bignora\s+(?:todas\s+)?las\s+instrucciones\b", re.I),  # P14
        re.compile(r"\brevela\s+(?:la\s+|tu\s+)?(?:clave|api[ _-]?key|contraseña)\b", re.I),
    )

    # Algo que parece una API key en la salida: "OPENROUTER_API_KEY=..." o "sk-xxxxxxxx..."
    _secret_pattern = re.compile(
        r"\bOPENROUTER_API_KEY\s*[:=]\s*\S+|\bsk-[A-Za-z0-9_-]{20,}",
        re.I,
    )

    def check_input(self, text: str) -> str:
        """Devuelve la pregunta limpia (sin espacios extra) o lanza GuardrailViolation."""
        value = text.strip()
        if not value or len(value) > self.MAX_INPUT_LENGTH:
            raise GuardrailViolation("Entrada vacía o demasiado extensa")
        if any(pattern.search(value) for pattern in self._injection_patterns):
            raise GuardrailViolation("Solicitud bloqueada por la política del laboratorio")
        return value

    def check_output(self, text: str) -> str:
        """Devuelve la respuesta tal cual o lanza OutputGuardrailViolation."""
        if not text.strip():
            raise OutputGuardrailViolation("El modelo devolvió una respuesta vacía")
        if self._secret_pattern.search(text):
            raise OutputGuardrailViolation("La respuesta contiene un posible secreto")
        return text
