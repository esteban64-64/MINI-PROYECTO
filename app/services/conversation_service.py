# ============================================================================
# CAPA: Servicio coordinador (Módulo IV)
# Define el ORDEN del flujo: existe → guardrail entrada → historial → memorias →
# agente → guardrail salida → guardar. No sabe de HTTP ni de SQL.
# ============================================================================
from app.guardrails.service import GuardrailService
from app.memory.repository import MemoryRepository
from app.services.agent_service import AgentResult, AgentService

MAX_MEMORIES = 10  # límite de memorias explícitas por conversación


class ConversationNotFound(Exception):
    """La conversación no existe (→ HTTP 404)."""


class MemoryLimitReached(Exception):
    """Se superó el máximo de memorias por conversación (→ HTTP 409)."""


class ConversationService:
    """Coordina guardrails, historial, memorias, agente y guardado."""

    def __init__(
        self,
        repository: MemoryRepository,
        agent: AgentService,
        guardrails: GuardrailService,
        max_context_messages: int = 8,
    ):
        # Recibe sus piezas desde afuera (inyección de dependencias):
        # así los tests pueden pasarle una base temporal y un LLM falso.
        self.repository = repository
        self.agent = agent
        self.guardrails = guardrails
        self.max_context_messages = max_context_messages

    def ensure_exists(self, conversation_id: str) -> None:
        """Lanza ConversationNotFound si el UUID no está en la base (P13)."""
        if not self.repository.conversation_exists(conversation_id):
            raise ConversationNotFound("Conversación no encontrada")

    # ---------- conversaciones ----------

    def create(self) -> str:
        """P02: crea una conversación vacía y devuelve su UUID."""
        return self.repository.create_conversation()

    def list_conversations(self) -> list[dict[str, str]]:
        return self.repository.list_conversations()

    def messages(self, conversation_id: str) -> list[dict[str, str]]:
        """P03/P06/P07: TODO el historial (sin límite), en orden."""
        self.ensure_exists(conversation_id)
        return self.repository.list_messages(conversation_id)

    def delete(self, conversation_id: str) -> None:
        self.ensure_exists(conversation_id)
        self.repository.delete_conversation(conversation_id)

    # ---------- memorias ----------

    def memories(self, conversation_id: str) -> list[dict[str, str]]:
        """P10: lista las memorias explícitas."""
        self.ensure_exists(conversation_id)
        return self.repository.list_memories(conversation_id)

    def remember(self, conversation_id: str, fact: str) -> dict[str, str]:
        """P09: guarda un hecho. También pasa por el guardrail de entrada."""
        self.ensure_exists(conversation_id)
        checked = self.guardrails.check_input(fact)
        if len(self.repository.list_memories(conversation_id)) >= MAX_MEMORIES:
            raise MemoryLimitReached(f"Máximo de {MAX_MEMORIES} memorias por conversación")
        return self.repository.add_memory(conversation_id, checked)

    def forget(self, conversation_id: str, memory_id: str) -> bool:
        """P11: borra UNA memoria. El historial de mensajes no se toca."""
        self.ensure_exists(conversation_id)
        return self.repository.delete_memory(conversation_id, memory_id)

    # ---------- turno de conversación (el flujo del diagrama de secuencia) ----------

    async def reply(
        self,
        conversation_id: str,
        question: str,
        *,
        temperature: float = 0.3,
        top_p: float = 1.0,
        max_tokens: int = 300,
        confirm_actions: bool = False,
        max_steps: int = 3,
    ) -> tuple[AgentResult, int]:
        # 1. La conversación debe existir (si no → 404, sin crearla)
        self.ensure_exists(conversation_id)

        # 2. Guardrail de entrada ANTES de gastar tokens (si falla → 422, no se guarda nada)
        safe_question = self.guardrails.check_input(question)

        # 3. Últimos N mensajes persistidos (ventana de contexto)
        #    En P18 había 12 mensajes guardados pero solo se enviaron 8.
        history = self.repository.list_messages(
            conversation_id, limit=self.max_context_messages
        )

        # 4. Memorias explícitas de esta conversación (P10: "prefiere Python")
        facts = [m["fact"] for m in self.repository.list_memories(conversation_id)]

        # 5. Agente del Módulo III, ahora con historial y memorias
        result = await self.agent.ask(
            safe_question,
            temperature=temperature,
            top_p=top_p,
            max_tokens=max_tokens,
            confirm_actions=confirm_actions,
            max_steps=max_steps,
            history=history,
            memory_facts=facts,
        )

        # 6. Guardrail de salida (si falla → 502, no se guarda nada)
        safe_answer = self.guardrails.check_output(result.answer)

        # 7. Persistir solo cuando todo salió bien
        self.repository.save_turn(conversation_id, safe_question, safe_answer)

        # 8. Respuesta + cuántos mensajes previos se enviaron como contexto
        return (
            AgentResult(answer=safe_answer, model=result.model, tools_used=result.tools_used),
            len(history),
        )
