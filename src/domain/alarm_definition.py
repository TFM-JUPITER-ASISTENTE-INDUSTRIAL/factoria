from dataclasses import dataclass


@dataclass(frozen=True)
class AlarmDefinition:
    definition_id: int
    external_alarm_id: str
    machine_id: int
    alarm_code: str
    alarm_name: str
    tag_id: str
    severity: str
    sensor_id: int | None = None
    component: str | None = None
    sensor_type: str | None = None
    description: str | None = None
    probable_causes: list[str] | None = None
    immediate_safety_actions: list[str] | None = None
    resolution_steps: list[str] | None = None
    reset_conditions: list[str] | None = None
    restart_validation: list[str] | None = None
    required_profile: str | None = None
    loto_required: bool | None = None
    estimated_downtime_minutes: int | None = None
