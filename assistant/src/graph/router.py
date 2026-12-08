import re
from collections.abc import Mapping
from enum import StrEnum

from pydantic import BaseModel

# Patrón estructural agnóstico de códigos de alarma (p. ej. DEN-0002, PAL-010, ALM-ETI-004).
DEFAULT_ALARM_CODE_PATTERN = re.compile(r"\b(?:ALM-)?([A-Z]{2,6}-\d{3,6})\b", re.IGNORECASE)


class RouteTarget(StrEnum):
    SQL = "sql"
    RAG = "rag"


class RouteDecision(BaseModel):
    """Decisión determinista del router SQL vs RAG."""

    target: RouteTarget
    alarm_code: str | None = None
    machine_id: str | None = None
    reason: str


def infer_machine_id(
    message: str,
    *,
    machine_aliases: Mapping[str, str] | None = None,
) -> str | None:
    """Infiere el machine_id canónico a partir de un diccionario de alias inyectado."""
    if not machine_aliases:
        return None
    lowered = message.lower()
    for alias, machine_id in machine_aliases.items():
        if alias.lower() in lowered:
            return machine_id
    return None


def extract_alarm_code(
    message: str,
    *,
    pattern: re.Pattern[str] = DEFAULT_ALARM_CODE_PATTERN,
) -> str | None:
    """Extrae un código de alarma estructural si aparece en el texto."""
    match = pattern.search(message)
    return match.group(1).upper() if match else None


def route_query(
    message: str,
    *,
    alarm_code: str | None = None,
    machine_id: str | None = None,
    machine_aliases: Mapping[str, str] | None = None,
    alarm_code_pattern: re.Pattern[str] = DEFAULT_ALARM_CODE_PATTERN,
) -> RouteDecision:
    """Enruta a SQL si hay código exacto; en caso contrario a RAG en Qdrant."""
    normalized_machine = (
        machine_id.strip().upper()
        if machine_id
        else infer_machine_id(message, machine_aliases=machine_aliases)
    )
    explicit_code = (
        alarm_code.strip().upper()
        if alarm_code
        else extract_alarm_code(message, pattern=alarm_code_pattern)
    )

    if explicit_code:
        return RouteDecision(
            target=RouteTarget.SQL,
            alarm_code=explicit_code,
            machine_id=normalized_machine,
            reason=f"Código exacto detectado ({explicit_code}): consulta determinista en plant-api.",
        )

    return RouteDecision(
        target=RouteTarget.RAG,
        alarm_code=None,
        machine_id=normalized_machine,
        reason="Consulta abierta por síntomas: búsqueda semántica en Qdrant.",
    )
