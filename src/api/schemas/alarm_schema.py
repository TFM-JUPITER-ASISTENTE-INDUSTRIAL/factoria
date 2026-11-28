from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.domain.alarm import AlarmStatus


class AlarmResponse(BaseModel):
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
    status: AlarmStatus
    triggered_at: datetime
    resolved_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class AlarmDefinitionResponse(BaseModel):
    definition_id: int
    external_alarm_id: str
    machine_id: int
    sensor_id: int | None = None
    alarm_code: str
    sensor_type: str | None = None
    alarm_name: str
    tag_id: str
    component: str | None = None
    severity: str
    description: str | None = None
    probable_causes: list[str] | None = None
    immediate_safety_actions: list[str] | None = None
    resolution_steps: list[str] | None = None
    reset_conditions: list[str] | None = None
    restart_validation: list[str] | None = None
    required_profile: str | None = None
    loto_required: bool | None = None
    estimated_downtime_minutes: int | None = None

    model_config = ConfigDict(from_attributes=True)
