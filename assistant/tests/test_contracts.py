from fastapi.testclient import TestClient

from src.api.main import create_app
from src.schemas.contracts import (
    AlarmSeverity,
    OperationMode,
    TechnicalProfile,
    WorkOrder,
    WorkOrderStatus,
)


def test_health_and_mode_endpoints() -> None:
    client = TestClient(create_app())

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["mode"] == "COPILOT"

    updated = client.patch("/assistant/autonomy/mode", json={"mode": "AUTONOMOUS"})
    assert updated.status_code == 200
    assert updated.json()["mode"] == "AUTONOMOUS"


def test_work_order_contract_validation() -> None:
    order = WorkOrder(
        work_order_id="wo-1",
        alarm_id=42,
        machine_external_id="DENESTER-01",
        alarm_code="DEN-0002",
        severity=AlarmSeverity.CRITICAL_ERROR,
        mode=OperationMode.AUTONOMOUS,
        assigned_profile=TechnicalProfile.MAINTENANCE,
        loto_required=True,
        safety_actions=["Aplicar bloqueo y consignacion (LOTO)"],
        action_plan=["Retirar bandeja atascada"],
        estimated_downtime_minutes=20,
        status=WorkOrderStatus.PENDING_APPROVAL,
        hitl_required=True,
        sources=["ALM-DEN-0002 (DEN-0002)"],
    )

    assert order.hitl_required is True
    assert order.status == WorkOrderStatus.PENDING_APPROVAL

    it_order = order.model_copy(
        update={
            "work_order_id": "wo-2",
            "assigned_profile": TechnicalProfile.IT_SERIALIZATION,
            "loto_required": False,
            "estimated_downtime_minutes": 15,
        }
    )
    assert it_order.assigned_profile == TechnicalProfile.IT_SERIALIZATION
