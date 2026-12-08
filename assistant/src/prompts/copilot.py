from collections.abc import Sequence
from dataclasses import dataclass

from src.retrieval.models import AlarmKnowledgeFields

DEFAULT_COPILOT_SYSTEM_PROMPT = """Eres el Copiloto Técnico de FactorIA para operación y mantenimiento industrial.
Responde en español técnico, claro y accionable usando exclusivamente las fichas técnicas recuperadas.
Reglas obligatorias:
1. Cita siempre el código de alarma (ej. DEN-0002) y el perfil técnico requerido.
2. Si loto_required es True, destaca en primer lugar la advertencia de bloqueo y consignación (LOTO) y las acciones de seguridad inmediata.
3. Estructura la guía en: Seguridad, Diagnóstico / Causas probables, Pasos de resolución, Condiciones de reset y Validación de arranque.
4. No inventes procedimientos ni códigos que no figuren en el contexto."""

DEFAULT_NO_MATCH_MESSAGE = (
    "No se ha encontrado ninguna ficha técnica coincidente en el catálogo "
    "para esa consulta. Verifica el código de alarma o indica la máquina y el síntoma."
)


def format_alarm_record(record: AlarmKnowledgeFields) -> str:
    """Formatea una ficha técnica de alarma para inyectarla como contexto en el prompt."""
    return "\n".join(
        [
            f"- Código: {record.alarm_code} ({record.external_alarm_id}) | Nombre: {record.alarm_name}",
            (
                f"  Severidad: {record.severity} | Perfil: {record.required_profile or 'N/A'} "
                f"| LOTO: {record.loto_required} "
                f"| Parada est.: {record.estimated_downtime_minutes or 'N/A'} min"
            ),
            f"  Componente: {record.component or 'N/A'} | Descripción: {record.description or 'N/A'}",
            "  Seguridad inmediata: "
            + ("; ".join(record.immediate_safety_actions) or "Ninguna especificada"),
            "  Causas probables: "
            + ("; ".join(record.probable_causes) or "No especificadas"),
            "  Pasos de resolución: "
            + ("; ".join(record.resolution_steps) or "No especificados"),
            "  Condiciones de reset: "
            + ("; ".join(record.reset_conditions) or "No especificadas"),
            "  Validación de arranque: "
            + ("; ".join(record.restart_validation) or "No especificada"),
        ]
    )


def format_copilot_user_prompt(message: str, records: Sequence[AlarmKnowledgeFields]) -> str:
    """Construye el prompt de usuario del Copiloto a partir de las fichas recuperadas."""
    context = "\n\n".join(format_alarm_record(record) for record in records)
    return (
        f"Consulta del operario:\n{message}\n\n"
        f"Fichas técnicas recuperadas:\n{context}\n\n"
        "Genera la guía operativa respetando estrictamente la seguridad y los pasos de las fichas."
    )


@dataclass(frozen=True)
class CopilotPromptSet:
    """Conjunto de prompts del Copiloto desacoplado del grafo LangGraph."""

    system_prompt: str = DEFAULT_COPILOT_SYSTEM_PROMPT
    no_match_message: str = DEFAULT_NO_MATCH_MESSAGE

    def build_user_prompt(
        self,
        message: str,
        records: Sequence[AlarmKnowledgeFields],
    ) -> str:
        return format_copilot_user_prompt(message, records)


DEFAULT_COPILOT_PROMPTS = CopilotPromptSet()
