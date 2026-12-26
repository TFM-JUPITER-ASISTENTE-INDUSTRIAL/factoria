from datetime import UTC, datetime
from typing import Any, Literal, Protocol, TypedDict
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from src.retrieval.models import PlantAlarm, PlantAlarmDefinition
from src.retrieval.ports import PlantClient
from src.schemas.contracts import (
    AlarmSeverity,
    OperationMode,
    TechnicalProfile,
    WorkOrder,
    WorkOrderStatus,
)


class AlarmNotFoundError(LookupError):
    """La alarma solicitada no existe en plant-api."""


class AlarmNotActiveError(RuntimeError):
    """La alarma solicitada ya no se encuentra activa."""


class AlarmDefinitionNotFoundError(LookupError):
    """No existe ficha técnica asociada al código de alarma en PostgreSQL."""


class WorkOrderNotFoundError(LookupError):
    """La orden de trabajo solicitada no existe."""


class WorkOrderNotPendingError(RuntimeError):
    """La orden de trabajo ya fue resuelta o rechazada previamente."""


class AutonomousModeDisabledError(RuntimeError):
    """El barrido autónomo solo puede ejecutarse en modo AUTONOMOUS."""


class WorkOrderStore(Protocol):
    """Puerto de persistencia para órdenes de trabajo generadas por el orquestador."""

    def save(self, work_order: WorkOrder) -> WorkOrder: ...

    def get(self, work_order_id: str) -> WorkOrder | None: ...

    def get_active_by_alarm_id(self, alarm_id: int) -> WorkOrder | None: ...

    def list_all(self, *, status: WorkOrderStatus | None = None) -> list[WorkOrder]: ...


class InMemoryWorkOrderStore:
    """Almacén en memoria de órdenes de trabajo indexado por ID y alarma."""

    def __init__(self) -> None:
        self._orders: dict[str, WorkOrder] = {}

    def save(self, work_order: WorkOrder) -> WorkOrder:
        self._orders[work_order.work_order_id] = work_order
        return work_order

    def get(self, work_order_id: str) -> WorkOrder | None:
        return self._orders.get(work_order_id)

    def get_active_by_alarm_id(self, alarm_id: int) -> WorkOrder | None:
        for order in reversed(list(self._orders.values())):
            if order.alarm_id == alarm_id and order.status != WorkOrderStatus.REJECTED:
                return order
        return None

    def list_all(self, *, status: WorkOrderStatus | None = None) -> list[WorkOrder]:
        orders = list(reversed(list(self._orders.values())))
        if status is not None:
            return [order for order in orders if order.status == status]
        return orders


class AutonomousState(TypedDict, total=False):
    alarm_id: int
    work_order_id: str
    mode: str
    alarm_data: dict[str, Any]
    definition_data: dict[str, Any]
    assigned_profile: str
    severity: str
    hitl_required: bool
    approved: bool
    reviewer_note: str | None


def _resolve_profile(raw_profile: str | None) -> TechnicalProfile:
    if raw_profile:
        normalized = raw_profile.strip().upper()
        for member in TechnicalProfile:
            if member.value == normalized:
                return member
    return TechnicalProfile.MAINTENANCE


def _resolve_severity(raw_severity: str | None) -> AlarmSeverity:
    if raw_severity and raw_severity.strip().upper() == AlarmSeverity.CRITICAL_ERROR.value:
        return AlarmSeverity.CRITICAL_ERROR
    return AlarmSeverity.ERROR


def _build_action_plan(definition: PlantAlarmDefinition) -> list[str]:
    plan: list[str] = []
    plan.extend(definition.resolution_steps)
    for condition in definition.reset_conditions:
        plan.append(f"Reset: {condition}")
    for validation in definition.restart_validation:
        plan.append(f"Validación: {validation}")
    if not plan:
        plan.append(f"Inspeccionar componente afectado y verificar {definition.alarm_code}.")
    return plan


def _build_safety_actions(definition: PlantAlarmDefinition) -> list[str]:
    actions = list(definition.immediate_safety_actions)
    if definition.loto_required and not any("LOTO" in item.upper() for item in actions):
        actions.append("Aplicar procedimiento de bloqueo y consignación (LOTO) antes de intervenir.")
    return actions


class AutonomousOrchestrator:
    """Grafo LangGraph para diagnóstico determinista, despacho por perfil y pausa HITL."""

    def __init__(
        self,
        *,
        plant_client: PlantClient,
        work_order_store: WorkOrderStore | None = None,
        checkpointer: BaseCheckpointSaver | None = None,
    ) -> None:
        self._plant = plant_client
        self._store = work_order_store or InMemoryWorkOrderStore()
        self._checkpointer = checkpointer or MemorySaver()
        self._graph = self._compile_graph()

    def _compile_graph(self):
        builder = StateGraph(AutonomousState)
        builder.add_node("fetch_alarm_context", self._fetch_alarm_context_node)
        builder.add_node("dispatch_subagent", self._dispatch_subagent_node)
        builder.add_node("safety_gate_hitl", self._safety_gate_hitl_node)
        builder.add_node("execute_resolution", self._execute_resolution_node)
        builder.add_node("reject_work_order", self._reject_work_order_node)

        builder.add_edge(START, "fetch_alarm_context")
        builder.add_edge("fetch_alarm_context", "dispatch_subagent")
        builder.add_edge("dispatch_subagent", "safety_gate_hitl")
        builder.add_conditional_edges(
            "safety_gate_hitl",
            self._route_after_gate,
            {
                "execute_resolution": "execute_resolution",
                "reject_work_order": "reject_work_order",
            },
        )
        builder.add_edge("execute_resolution", END)
        builder.add_edge("reject_work_order", END)

        return builder.compile(checkpointer=self._checkpointer)

    def _fetch_alarm_context_node(self, state: AutonomousState) -> AutonomousState:
        alarm_id = state["alarm_id"]
        alarm = self._plant.get_alarm(alarm_id)
        if alarm is None:
            raise AlarmNotFoundError(f"Alarma {alarm_id} no encontrada en plant-api.")
        if alarm.status.upper() != "ACTIVE":
            raise AlarmNotActiveError(
                f"La alarma {alarm_id} ({alarm.error_code}) está en estado {alarm.status}."
            )

        definition = self._plant.get_alarm_definition_by_code(
            alarm.error_code,
            machine_external_id=alarm.machine_external_id,
        )
        if definition is None:
            raise AlarmDefinitionNotFoundError(
                f"No existe definición técnica para el código {alarm.error_code}."
            )

        severity = _resolve_severity(definition.severity or alarm.severity)
        assigned_profile = _resolve_profile(definition.required_profile)
        return {
            "alarm_data": alarm.model_dump(mode="json"),
            "definition_data": definition.model_dump(mode="json"),
            "severity": severity.value,
            "assigned_profile": assigned_profile.value,
        }

    def _dispatch_subagent_node(self, state: AutonomousState) -> AutonomousState:
        alarm = PlantAlarm.model_validate(state["alarm_data"])
        definition = PlantAlarmDefinition.model_validate(state["definition_data"])
        severity = AlarmSeverity(state["severity"])
        profile = TechnicalProfile(state["assigned_profile"])
        mode = OperationMode(state["mode"])
        hitl_required = severity == AlarmSeverity.CRITICAL_ERROR or mode == OperationMode.COPILOT

        trace = [
            f"[{profile.value}] Ficha {definition.alarm_code} recuperada de plant-api.",
            f"[{profile.value}] Diagnóstico: {definition.alarm_name}.",
        ]
        if hitl_required:
            reason = (
                "severidad CRITICAL_ERROR"
                if severity == AlarmSeverity.CRITICAL_ERROR
                else "modo COPILOT"
            )
            trace.append(
                f"[HITL_GATE] Bloqueo preventivo activado ({reason}); esperando aprobación humana."
            )
        else:
            trace.append(
                f"[{profile.value}] Validación autónoma completada; autorizada resolución en planta."
            )

        work_order = WorkOrder(
            work_order_id=state["work_order_id"],
            alarm_id=alarm.alarm_id,
            machine_external_id=alarm.machine_external_id or f"MACHINE-{alarm.machine_id}",
            alarm_code=definition.alarm_code,
            severity=severity,
            mode=mode,
            assigned_profile=profile,
            loto_required=definition.loto_required,
            safety_actions=_build_safety_actions(definition),
            action_plan=_build_action_plan(definition),
            estimated_downtime_minutes=definition.estimated_downtime_minutes or 0,
            status=WorkOrderStatus.PENDING_APPROVAL,
            hitl_required=hitl_required,
            sources=[f"{definition.external_alarm_id} ({definition.alarm_code})"],
            subagent_trace=trace,
        )
        self._store.save(work_order)
        return {"hitl_required": hitl_required}

    def _get_required_work_order(self, state: AutonomousState) -> WorkOrder:
        work_order_id = state["work_order_id"]
        work_order = self._store.get(work_order_id)
        if work_order is None:
            raise WorkOrderNotFoundError(f"Orden de trabajo {work_order_id} no encontrada.")
        return work_order

    def _safety_gate_hitl_node(self, state: AutonomousState) -> AutonomousState:
        if not state.get("hitl_required"):
            return {"approved": True}

        work_order = self._get_required_work_order(state)
        decision = interrupt(
            {
                "work_order_id": work_order.work_order_id,
                "alarm_id": work_order.alarm_id,
                "alarm_code": work_order.alarm_code,
                "severity": work_order.severity.value,
                "loto_required": work_order.loto_required,
                "safety_actions": work_order.safety_actions,
            }
        )
        approved = bool(decision.get("approved")) if isinstance(decision, dict) else bool(decision)
        reviewer_note = decision.get("reviewer_note") if isinstance(decision, dict) else None
        return {"approved": approved, "reviewer_note": reviewer_note}

    @staticmethod
    def _route_after_gate(
        state: AutonomousState,
    ) -> Literal["execute_resolution", "reject_work_order"]:
        if state.get("approved"):
            return "execute_resolution"
        return "reject_work_order"

    def _execute_resolution_node(self, state: AutonomousState) -> AutonomousState:
        work_order = self._get_required_work_order(state)
        self._plant.resolve_alarm(work_order.alarm_id)

        final_status = (
            WorkOrderStatus.APPROVED
            if work_order.hitl_required
            else WorkOrderStatus.AUTO_RESOLVED
        )
        action_label = "Aprobación humana recibida" if work_order.hitl_required else "Auto-resolución"
        updated = work_order.model_copy(
            update={
                "status": final_status,
                "reviewer_note": state.get("reviewer_note"),
                "resolved_at": datetime.now(UTC),
                "subagent_trace": [
                    *work_order.subagent_trace,
                    f"[{work_order.assigned_profile.value}] {action_label}; alarma {work_order.alarm_id} cerrada en plant-api.",
                ],
            }
        )
        self._store.save(updated)
        return {}

    def _reject_work_order_node(self, state: AutonomousState) -> AutonomousState:
        work_order = self._get_required_work_order(state)
        updated = work_order.model_copy(
            update={
                "status": WorkOrderStatus.REJECTED,
                "reviewer_note": state.get("reviewer_note"),
                "subagent_trace": [
                    *work_order.subagent_trace,
                    f"[HITL_GATE] Orden rechazada por operador; alarma {work_order.alarm_id} permanece ACTIVE.",
                ],
            }
        )
        self._store.save(updated)
        return {}

    def diagnose_alarm(
        self,
        alarm_id: int,
        *,
        mode: OperationMode = OperationMode.AUTONOMOUS,
    ) -> WorkOrder:
        """Ejecuta el grafo de diagnóstico y despacho para una alarma activa."""
        existing = self._store.get_active_by_alarm_id(alarm_id)
        if existing is not None:
            return existing

        work_order_id = f"wo-{uuid4().hex[:12]}"
        config = {"configurable": {"thread_id": work_order_id}}
        self._graph.invoke(
            {
                "alarm_id": alarm_id,
                "work_order_id": work_order_id,
                "mode": mode.value,
            },
            config=config,
        )
        saved = self._store.get(work_order_id)
        if saved is None:
            raise RuntimeError(f"No se pudo persistir la orden de trabajo {work_order_id}.")
        return saved

    def approve_work_order(
        self,
        work_order_id: str,
        *,
        approved: bool,
        reviewer_note: str | None = None,
    ) -> WorkOrder:
        """Reanuda un hilo pausado en LangGraph tras la decisión humana."""
        work_order = self._store.get(work_order_id)
        if work_order is None:
            raise WorkOrderNotFoundError(f"Orden de trabajo {work_order_id} no encontrada.")
        if work_order.status != WorkOrderStatus.PENDING_APPROVAL:
            raise WorkOrderNotPendingError(
                f"La orden {work_order_id} está en estado {work_order.status} y no admite revisión."
            )

        config = {"configurable": {"thread_id": work_order_id}}
        self._graph.invoke(
            Command(resume={"approved": approved, "reviewer_note": reviewer_note}),
            config=config,
        )
        updated = self._store.get(work_order_id)
        if updated is None:
            raise RuntimeError(f"No se encontró la orden actualizada {work_order_id}.")
        return updated

    def list_work_orders(self, *, status: WorkOrderStatus | None = None) -> list[WorkOrder]:
        """Lista las órdenes de trabajo registradas, opcionalmente filtradas por estado."""
        return self._store.list_all(status=status)

    def run_autonomous_tick(self, *, mode: OperationMode) -> list[WorkOrder]:
        """Procesa las alarmas activas sin orden de trabajo asociada en modo AUTONOMOUS."""
        if mode != OperationMode.AUTONOMOUS:
            raise AutonomousModeDisabledError(
                "El barrido autónomo requiere que el modo activo sea AUTONOMOUS."
            )

        active_alarms = self._plant.list_alarms(status="ACTIVE")
        dispatched: list[WorkOrder] = []
        for alarm in active_alarms:
            if self._store.get_active_by_alarm_id(alarm.alarm_id) is not None:
                continue
            dispatched.append(self.diagnose_alarm(alarm.alarm_id, mode=mode))
        return dispatched
