from datetime import UTC, datetime

import pytest

from src.graph.autonomous import (
    AlarmNotActiveError,
    AlarmNotFoundError,
    AutonomousModeDisabledError,
    AutonomousOrchestrator,
    WorkOrderNotPendingError,
)
from src.retrieval.models import PlantAlarm, PlantAlarmDefinition, PlantMachine
from src.schemas.contracts import (
    AlarmSeverity,
    OperationMode,
    TechnicalProfile,
    WorkOrderStatus,
)


class FakeAutonomousPlantClient:
    def __init__(
        self,
        *,
        alarms: list[PlantAlarm],
        definitions: dict[str, PlantAlarmDefinition],
    ) -> None:
        self._alarms = {alarm.alarm_id: alarm for alarm in alarms}
        self._definitions = {code.upper(): definition for code, definition in definitions.items()}
        self.resolved_alarm_ids: list[int] = []

    def list_machines(self) -> list[PlantMachine]:
        return []

    def list_alarms(
        self,
        *,
        status: str | None = None,
        machine_id: int | None = None,
    ) -> list[PlantAlarm]:
        result = list(self._alarms.values())
        if status is not None:
            result = [alarm for alarm in result if alarm.status.upper() == status.upper()]
        if machine_id is not None:
            result = [alarm for alarm in result if alarm.machine_id == machine_id]
        return result

    def get_alarm(self, alarm_id: int) -> PlantAlarm | None:
        return self._alarms.get(alarm_id)

    def get_alarm_definition_by_code(
        self,
        alarm_code: str,
        *,
        machine_external_id: str | None = None,
    ) -> PlantAlarmDefinition | None:
        _ = machine_external_id
        return self._definitions.get(alarm_code.upper())

    def resolve_alarm(self, alarm_id: int) -> PlantAlarm:
        alarm = self._alarms[alarm_id]
        resolved = alarm.model_copy(update={"status": "RESOLVED", "resolved_at": datetime.now(UTC)})
        self._alarms[alarm_id] = resolved
        self.resolved_alarm_ids.append(alarm_id)
        return resolved


def _make_alarm(
    alarm_id: int,
    error_code: str,
    severity: str,
    *,
    status: str = "ACTIVE",
) -> PlantAlarm:
    return PlantAlarm(
        alarm_id=alarm_id,
        machine_id=1,
        machine_external_id="DENESTER-01",
        error_code=error_code,
        severity=severity,
        status=status,
        triggered_at=datetime.now(UTC),
    )


def _make_definition(
    alarm_code: str,
    severity: str,
    profile: str,
    *,
    loto_required: bool,
) -> PlantAlarmDefinition:
    return PlantAlarmDefinition(
        definition_id=10,
        machine_id=1,
        external_alarm_id=f"ALM-{alarm_code}",
        alarm_code=alarm_code,
        alarm_name=f"Fallo {alarm_code}",
        severity=severity,
        immediate_safety_actions=["Verificar zona segura"],
        resolution_steps=["Ejecutar ajuste técnico"],
        reset_conditions=["Rearmar pulsador"],
        restart_validation=["Comprobar 2 ciclos"],
        required_profile=profile,
        loto_required=loto_required,
        estimated_downtime_minutes=12,
    )


def test_autonomous_auto_resolves_standard_error() -> None:
    plant = FakeAutonomousPlantClient(
        alarms=[_make_alarm(1, "DEN-0001", "ERROR")],
        definitions={
            "DEN-0001": _make_definition("DEN-0001", "ERROR", "OPERATOR", loto_required=False)
        },
    )
    orchestrator = AutonomousOrchestrator(plant_client=plant)

    work_order = orchestrator.diagnose_alarm(1, mode=OperationMode.AUTONOMOUS)

    assert work_order.status == WorkOrderStatus.AUTO_RESOLVED
    assert work_order.hitl_required is False
    assert work_order.assigned_profile == TechnicalProfile.OPERATOR
    assert work_order.severity == AlarmSeverity.ERROR
    assert work_order.resolved_at is not None
    assert plant.resolved_alarm_ids == [1]
    assert any("Auto-resolución" in step for step in work_order.subagent_trace)


def test_autonomous_interrupts_critical_error_and_resolves_on_approval() -> None:
    plant = FakeAutonomousPlantClient(
        alarms=[_make_alarm(2, "DEN-0002", "CRITICAL_ERROR")],
        definitions={
            "DEN-0002": _make_definition(
                "DEN-0002", "CRITICAL_ERROR", "MAINTENANCE", loto_required=True
            )
        },
    )
    orchestrator = AutonomousOrchestrator(plant_client=plant)

    paused_order = orchestrator.diagnose_alarm(2, mode=OperationMode.AUTONOMOUS)

    assert paused_order.status == WorkOrderStatus.PENDING_APPROVAL
    assert paused_order.hitl_required is True
    assert paused_order.loto_required is True
    assert paused_order.assigned_profile == TechnicalProfile.MAINTENANCE
    assert plant.resolved_alarm_ids == []

    approved_order = orchestrator.approve_work_order(
        paused_order.work_order_id,
        approved=True,
        reviewer_note="LOTO verificado en campo",
    )

    assert approved_order.status == WorkOrderStatus.APPROVED
    assert approved_order.reviewer_note == "LOTO verificado en campo"
    assert approved_order.resolved_at is not None
    assert plant.resolved_alarm_ids == [2]

    with pytest.raises(WorkOrderNotPendingError):
        orchestrator.approve_work_order(paused_order.work_order_id, approved=True)


def test_autonomous_rejects_critical_error_without_resolving_plant() -> None:
    plant = FakeAutonomousPlantClient(
        alarms=[_make_alarm(3, "DEN-0003", "CRITICAL_ERROR")],
        definitions={
            "DEN-0003": _make_definition(
                "DEN-0003", "CRITICAL_ERROR", "AUTOMATION", loto_required=True
            )
        },
    )
    orchestrator = AutonomousOrchestrator(plant_client=plant)

    paused_order = orchestrator.diagnose_alarm(3, mode=OperationMode.AUTONOMOUS)
    rejected_order = orchestrator.approve_work_order(
        paused_order.work_order_id,
        approved=False,
        reviewer_note="Falta bloqueo físico de energía",
    )

    assert rejected_order.status == WorkOrderStatus.REJECTED
    assert rejected_order.reviewer_note == "Falta bloqueo físico de energía"
    assert plant.resolved_alarm_ids == []
    assert plant.get_alarm(3) is not None
    assert plant.get_alarm(3).status == "ACTIVE"  # type: ignore[union-attr]


def test_copilot_mode_requires_hitl_even_for_standard_error() -> None:
    plant = FakeAutonomousPlantClient(
        alarms=[_make_alarm(4, "DEN-0004", "ERROR")],
        definitions={
            "DEN-0004": _make_definition("DEN-0004", "ERROR", "QUALITY", loto_required=False)
        },
    )
    orchestrator = AutonomousOrchestrator(plant_client=plant)

    order = orchestrator.diagnose_alarm(4, mode=OperationMode.COPILOT)

    assert order.status == WorkOrderStatus.PENDING_APPROVAL
    assert order.hitl_required is True
    assert plant.resolved_alarm_ids == []


def test_autonomous_tick_processes_only_new_active_alarms() -> None:
    plant = FakeAutonomousPlantClient(
        alarms=[
            _make_alarm(10, "DEN-0010", "ERROR"),
            _make_alarm(11, "DEN-0011", "CRITICAL_ERROR"),
            _make_alarm(12, "DEN-0012", "ERROR", status="RESOLVED"),
        ],
        definitions={
            "DEN-0010": _make_definition("DEN-0010", "ERROR", "OPERATOR", loto_required=False),
            "DEN-0011": _make_definition(
                "DEN-0011", "CRITICAL_ERROR", "MAINTENANCE", loto_required=True
            ),
            "DEN-0012": _make_definition("DEN-0012", "ERROR", "OPERATOR", loto_required=False),
        },
    )
    orchestrator = AutonomousOrchestrator(plant_client=plant)

    with pytest.raises(AutonomousModeDisabledError):
        orchestrator.run_autonomous_tick(mode=OperationMode.COPILOT)

    first_tick = orchestrator.run_autonomous_tick(mode=OperationMode.AUTONOMOUS)
    assert len(first_tick) == 2
    assert plant.resolved_alarm_ids == [10]

    second_tick = orchestrator.run_autonomous_tick(mode=OperationMode.AUTONOMOUS)
    assert second_tick == []


def test_diagnose_validates_missing_and_resolved_alarms() -> None:
    plant = FakeAutonomousPlantClient(
        alarms=[_make_alarm(20, "DEN-0020", "ERROR", status="RESOLVED")],
        definitions={
            "DEN-0020": _make_definition("DEN-0020", "ERROR", "OPERATOR", loto_required=False)
        },
    )
    orchestrator = AutonomousOrchestrator(plant_client=plant)

    with pytest.raises(AlarmNotFoundError):
        orchestrator.diagnose_alarm(999, mode=OperationMode.AUTONOMOUS)

    with pytest.raises(AlarmNotActiveError):
        orchestrator.diagnose_alarm(20, mode=OperationMode.AUTONOMOUS)
