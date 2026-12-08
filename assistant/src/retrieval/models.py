from datetime import datetime

from pydantic import BaseModel, Field


class PlantMachine(BaseModel):
    """Representación mínima de máquina devuelta por plant-api."""

    machine_id: int
    external_id: str | None = None
    name: str
    status: str


class PlantAlarm(BaseModel):
    """Alarma activa o histórica devuelta por plant-api."""

    alarm_id: int
    sensor_id: int | None = None
    machine_id: int
    machine_name: str | None = None
    machine_external_id: str | None = None
    sensor_name: str | None = None
    sensor_type: str | None = None
    alarm_definition_id: int | None = None
    external_alarm_id: str | None = None
    error_code: str
    alarm_name: str | None = None
    tag_id: str | None = None
    severity: str | None = None
    component: str | None = None
    status: str
    triggered_at: datetime
    resolved_at: datetime | None = None


class AlarmKnowledgeFields(BaseModel):
    """Campos técnicos compartidos entre PostgreSQL (plant-api) y Qdrant."""

    external_alarm_id: str
    alarm_code: str
    alarm_name: str
    severity: str
    sensor_type: str | None = None
    tag_id: str | None = None
    component: str | None = None
    description: str | None = None
    probable_causes: list[str] = Field(default_factory=list)
    immediate_safety_actions: list[str] = Field(default_factory=list)
    resolution_steps: list[str] = Field(default_factory=list)
    reset_conditions: list[str] = Field(default_factory=list)
    restart_validation: list[str] = Field(default_factory=list)
    required_profile: str | None = None
    loto_required: bool = False
    estimated_downtime_minutes: int | None = None


class PlantAlarmDefinition(AlarmKnowledgeFields):
    """Definición enriquecida devuelta por GET /alarm-definitions en plant-api."""

    definition_id: int
    machine_id: int
    sensor_id: int | None = None


class KnowledgeHit(AlarmKnowledgeFields):
    """Resultado de búsqueda semántica recuperado desde Qdrant."""

    machine_id: str
    machine_name: str | None = None
    score: float
