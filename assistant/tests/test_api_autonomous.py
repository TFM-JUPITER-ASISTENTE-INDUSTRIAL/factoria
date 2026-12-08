from fastapi.testclient import TestClient

from src.api.main import create_app
from src.graph.autonomous import AutonomousOrchestrator
from tests.test_graph_autonomous import (
    FakeAutonomousPlantClient,
    _make_alarm,
    _make_definition,
)


def test_autonomous_api_end_to_end_hitl_flow() -> None:
    plant = FakeAutonomousPlantClient(
        alarms=[
            _make_alarm(1, "DEN-0001", "ERROR"),
            _make_alarm(2, "DEN-0002", "CRITICAL_ERROR"),
        ],
        definitions={
            "DEN-0001": _make_definition("DEN-0001", "ERROR", "OPERATOR", loto_required=False),
            "DEN-0002": _make_definition(
                "DEN-0002", "CRITICAL_ERROR", "MAINTENANCE", loto_required=True
            ),
        },
    )
    orchestrator = AutonomousOrchestrator(plant_client=plant)
    client = TestClient(create_app(autonomous_orchestrator=orchestrator))

    # En modo COPILOT por defecto, tick autónomo debe devolver 409
    assert client.post("/assistant/autonomy/tick").status_code == 409

    # Cambiar a modo AUTONOMOUS y ejecutar barrido
    mode_res = client.patch("/assistant/autonomy/mode", json={"mode": "AUTONOMOUS"})
    assert mode_res.status_code == 200
    assert mode_res.json()["mode"] == "AUTONOMOUS"

    tick_res = client.post("/assistant/autonomy/tick")
    assert tick_res.status_code == 200
    tick_body = tick_res.json()
    assert tick_body["processed_count"] == 2
    assert plant.resolved_alarm_ids == [1]

    # Listar solo las pendientes de aprobación HITL
    pending_res = client.get("/assistant/work-orders", params={"status": "PENDING_APPROVAL"})
    assert pending_res.status_code == 200
    pending_orders = pending_res.json()
    assert len(pending_orders) == 1
    critical_wo_id = pending_orders[0]["work_order_id"]
    assert pending_orders[0]["alarm_code"] == "DEN-0002"

    # Aprobar la orden crítica para reanudar LangGraph y cerrar en planta
    approve_res = client.post(
        f"/assistant/work-orders/{critical_wo_id}/approve",
        json={"approved": True, "reviewer_note": "Candado LOTO verificado"},
    )
    assert approve_res.status_code == 200
    approved_body = approve_res.json()
    assert approved_body["status"] == "APPROVED"
    assert approved_body["reviewer_note"] == "Candado LOTO verificado"
    assert plant.resolved_alarm_ids == [1, 2]

    # Re-aprobar una orden ya cerrada devuelve 409
    assert (
        client.post(
            f"/assistant/work-orders/{critical_wo_id}/approve",
            json={"approved": True},
        ).status_code
        == 409
    )


def test_diagnose_and_approve_error_codes() -> None:
    plant = FakeAutonomousPlantClient(alarms=[], definitions={})
    orchestrator = AutonomousOrchestrator(plant_client=plant)
    client = TestClient(create_app(autonomous_orchestrator=orchestrator))

    assert client.post("/assistant/diagnose/404").status_code == 404
    assert (
        client.post(
            "/assistant/work-orders/wo-missing/approve",
            json={"approved": True},
        ).status_code
        == 404
    )
