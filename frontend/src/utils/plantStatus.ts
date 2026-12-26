import type {
  AlarmResponse,
  DerivedMachineStatus,
  MachineResponse,
  MachineViewModel,
} from "../types/plant";

/**
 * Orden físico de la línea de proceso según ADR-004.
 */
export const PROCESS_LINE_ORDER = [
  "DENESTER-01",
  "TERMOFORMADORA-01",
  "ESTUCHADORA-01",
  "SERIALIZADORA-01",
  "ENCAJADORA-01",
] as const;

function getOrderIndex(externalId: string | null): number {
  if (!externalId) {
    return PROCESS_LINE_ORDER.length;
  }
  const index = PROCESS_LINE_ORDER.indexOf(
    externalId as (typeof PROCESS_LINE_ORDER)[number],
  );
  return index === -1 ? PROCESS_LINE_ORDER.length : index;
}

export function sortMachinesByProcessLine(
  machines: MachineResponse[],
): MachineResponse[] {
  return [...machines].sort((a, b) => {
    const orderA = getOrderIndex(a.external_id);
    const orderB = getOrderIndex(b.external_id);
    if (orderA !== orderB) {
      return orderA - orderB;
    }
    return (a.machine_id ?? Number.MAX_SAFE_INTEGER) - (b.machine_id ?? Number.MAX_SAFE_INTEGER);
  });
}

export function isCriticalSeverity(severity: string | null | undefined): boolean {
  return (severity ?? "").toUpperCase() === "CRITICAL_ERROR";
}

export function deriveMachineStatus(
  machine: MachineResponse,
  activeAlarms: AlarmResponse[],
): DerivedMachineStatus {
  if (activeAlarms.some((alarm) => isCriticalSeverity(alarm.severity))) {
    return "CRITICAL_ERROR";
  }
  if (activeAlarms.length > 0 || machine.status === "ERROR") {
    return "ERROR";
  }
  if (machine.status === "MAINTENANCE") {
    return "MAINTENANCE";
  }
  return "ONLINE";
}

export function buildMachineViewModels(
  machines: MachineResponse[],
  activeAlarms: AlarmResponse[],
): MachineViewModel[] {
  const alarmsByMachine = new Map<number, AlarmResponse[]>();
  for (const alarm of activeAlarms) {
    const list = alarmsByMachine.get(alarm.machine_id) ?? [];
    list.push(alarm);
    alarmsByMachine.set(alarm.machine_id, list);
  }

  return sortMachinesByProcessLine(machines).map((machine, idx) => {
    const machineAlarms =
      machine.machine_id !== null
        ? [...(alarmsByMachine.get(machine.machine_id) ?? [])].sort((a, b) => {
            const critDiff =
              Number(isCriticalSeverity(b.severity)) -
              Number(isCriticalSeverity(a.severity));
            if (critDiff !== 0) {
              return critDiff;
            }
            return (
              new Date(b.triggered_at).getTime() -
              new Date(a.triggered_at).getTime()
            );
          })
        : [];

    const criticalCount = machineAlarms.filter((a) =>
      isCriticalSeverity(a.severity),
    ).length;

    return {
      machine,
      activeAlarms: machineAlarms,
      derivedStatus: deriveMachineStatus(machine, machineAlarms),
      criticalCount,
      errorCount: machineAlarms.length - criticalCount,
      processOrder: idx + 1,
    };
  });
}
