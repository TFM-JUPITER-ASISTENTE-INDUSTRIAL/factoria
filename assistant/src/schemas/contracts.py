from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class OperationMode(StrEnum):
    COPILOT = "COPILOT"
    AUTONOMOUS = "AUTONOMOUS"


class TechnicalProfile(StrEnum):
    OPERATOR = "OPERATOR"
    MAINTENANCE = "MAINTENANCE"
    AUTOMATION = "AUTOMATION"
    QUALITY = "QUALITY"
    IT_SERIALIZATION = "IT_SERIALIZATION"


class AlarmSeverity(StrEnum):
    ERROR = "ERROR"
    CRITICAL_ERROR = "CRITICAL_ERROR"


class WorkOrderStatus(StrEnum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    AUTO_RESOLVED = "AUTO_RESOLVED"


class WorkOrder(BaseModel):
    """Contrato de orden de trabajo generada por el asistente."""

    work_order_id: str
    alarm_id: int
    machine_external_id: str
    alarm_code: str
    severity: AlarmSeverity
    mode: OperationMode
    assigned_profile: TechnicalProfile
    loto_required: bool
    safety_actions: list[str] = Field(default_factory=list)
    action_plan: list[str] = Field(default_factory=list)
    estimated_downtime_minutes: int = Field(ge=0)
    status: WorkOrderStatus
    hitl_required: bool
    sources: list[str] = Field(default_factory=list)
    subagent_trace: list[str] = Field(default_factory=list)
    reviewer_note: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    resolved_at: datetime | None = None


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str
    mode: OperationMode
    plant_api_url: str
    qdrant_url: str


class ChatStreamRequest(BaseModel):
    message: str = Field(min_length=1)
    machine_id: str | None = None
    alarm_code: str | None = None
    session_id: str | None = None


class WorkOrderApprovalRequest(BaseModel):
    approved: bool
    reviewer_note: str | None = None


class AutonomyModeRequest(BaseModel):
    mode: OperationMode


class AutonomyModeResponse(BaseModel):
    mode: OperationMode


class AutonomyTickResponse(BaseModel):
    mode: OperationMode
    processed_count: int = Field(ge=0)
    work_orders: list[WorkOrder] = Field(default_factory=list)
