from typing import Protocol

from src.retrieval.models import (
    KnowledgeHit,
    PlantAlarm,
    PlantAlarmDefinition,
    PlantMachine,
)


class PlantClient(Protocol):
    """Puerto de acceso al servicio plant-api."""

    def list_machines(self) -> list[PlantMachine]: ...

    def list_alarms(
        self,
        *,
        status: str | None = None,
        machine_id: int | None = None,
    ) -> list[PlantAlarm]: ...

    def get_alarm(self, alarm_id: int) -> PlantAlarm | None: ...

    def get_alarm_definition_by_code(
        self,
        alarm_code: str,
        *,
        machine_external_id: str | None = None,
    ) -> PlantAlarmDefinition | None: ...

    def resolve_alarm(self, alarm_id: int) -> PlantAlarm: ...


class KnowledgeRetriever(Protocol):
    """Puerto de búsqueda semántica sobre la base vectorial de alarmas."""

    def search(
        self,
        query: str,
        *,
        machine_id: str | None = None,
        severity: str | None = None,
        required_profile: str | None = None,
        loto_required: bool | None = None,
        limit: int = 5,
    ) -> list[KnowledgeHit]: ...
