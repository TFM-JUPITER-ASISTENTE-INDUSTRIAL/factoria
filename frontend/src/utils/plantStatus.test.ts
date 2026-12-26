import { describe, expect, it } from "vitest";

import type { AlarmResponse, MachineResponse } from "../types/plant";
import {
  buildMachineViewModels,
  deriveMachineStatus,
  sortMachinesByProcessLine,
} from "./plantStatus";

function makeMachine(
  overrides: Partial<MachineResponse> & { machine_id: number; name: string },
): MachineResponse {
  return {
    external_id: null,
    status: "ONLINE",
    plc: { plc_id: overrides.machine_id, machine_id: overrides.machine_id },
    sensors: [],
    ...overrides,
  };
}

function makeAlarm(
  overrides: Partial<AlarmResponse> & { alarm_id: number; machine_id: number },
): AlarmResponse {
  return {
    sensor_id: 1,
    machine_name: "Test",
    machine_external_id: null,
    sensor_name: "SENSOR_1",
    sensor_type: "SENSOR",
    alarm_definition_id: 1,
    external_alarm_id: "ALM-1",
    error_code: "ERR-001",
    alarm_name: "Fallo de prueba",
    tag_id: "TAG.1",
    severity: "ERROR",
    component: "Motor",
    status: "ACTIVE",
    triggered_at: "2026-12-26T10:00:00Z",
    resolved_at: null,
    ...overrides,
  };
}

describe("sortMachinesByProcessLine", () => {
  it("ordena las 5 máquinas según el flujo físico de línea", () => {
    const unordered = [
      makeMachine({ machine_id: 5, name: "Encajadora", external_id: "ENCAJADORA-01" }),
      makeMachine({ machine_id: 3, name: "Estuchadora", external_id: "ESTUCHADORA-01" }),
      makeMachine({ machine_id: 1, name: "Denester", external_id: "DENESTER-01" }),
      makeMachine({ machine_id: 4, name: "Serializadora", external_id: "SERIALIZADORA-01" }),
      makeMachine({ machine_id: 2, name: "Termoformadora", external_id: "TERMOFORMADORA-01" }),
    ];

    const sorted = sortMachinesByProcessLine(unordered);

    expect(sorted.map((m) => m.external_id)).toEqual([
      "DENESTER-01",
      "TERMOFORMADORA-01",
      "ESTUCHADORA-01",
      "SERIALIZADORA-01",
      "ENCAJADORA-01",
    ]);
  });

  it("aplica fallback por machine_id para máquinas no listadas", () => {
    const machines = [
      makeMachine({ machine_id: 12, name: "Extra B", external_id: "EXTRA-B" }),
      makeMachine({ machine_id: 2, name: "Denester", external_id: "DENESTER-01" }),
      makeMachine({ machine_id: 9, name: "Extra A", external_id: "EXTRA-A" }),
    ];

    const sorted = sortMachinesByProcessLine(machines);

    expect(sorted.map((m) => m.machine_id)).toEqual([2, 9, 12]);
  });
});

describe("deriveMachineStatus", () => {
  it("devuelve ONLINE cuando no hay alarmas ni error", () => {
    const machine = makeMachine({ machine_id: 1, name: "Denester" });
    expect(deriveMachineStatus(machine, [])).toBe("ONLINE");
  });

  it("devuelve ERROR si existen alarmas normales o machine.status es ERROR", () => {
    const machine = makeMachine({ machine_id: 1, name: "Denester" });
    const alarm = makeAlarm({ alarm_id: 10, machine_id: 1, severity: "ERROR" });
    expect(deriveMachineStatus(machine, [alarm])).toBe("ERROR");
    expect(deriveMachineStatus({ ...machine, status: "ERROR" }, [])).toBe("ERROR");
  });

  it("prioriza CRITICAL_ERROR sobre ERROR cuando hay alarmas mixtas", () => {
    const machine = makeMachine({ machine_id: 1, name: "Denester", status: "ERROR" });
    const alarms = [
      makeAlarm({ alarm_id: 1, machine_id: 1, severity: "ERROR" }),
      makeAlarm({ alarm_id: 2, machine_id: 1, severity: "CRITICAL_ERROR" }),
    ];
    expect(deriveMachineStatus(machine, alarms)).toBe("CRITICAL_ERROR");
  });

  it("devuelve MAINTENANCE si no hay alarmas activas", () => {
    const machine = makeMachine({
      machine_id: 1,
      name: "Denester",
      status: "MAINTENANCE",
    });
    expect(deriveMachineStatus(machine, [])).toBe("MAINTENANCE");
  });
});

describe("buildMachineViewModels", () => {
  it("agrupa alarmas por machine_id, cuenta críticas y ordena la línea", () => {
    const machines = [
      makeMachine({ machine_id: 2, name: "Encajadora", external_id: "ENCAJADORA-01" }),
      makeMachine({ machine_id: 1, name: "Denester", external_id: "DENESTER-01" }),
    ];
    const alarms = [
      makeAlarm({
        alarm_id: 101,
        machine_id: 2,
        severity: "ERROR",
        triggered_at: "2026-12-26T10:01:00Z",
      }),
      makeAlarm({
        alarm_id: 102,
        machine_id: 2,
        severity: "CRITICAL_ERROR",
        triggered_at: "2026-12-26T10:00:00Z",
      }),
    ];

    const vms = buildMachineViewModels(machines, alarms);

    expect(vms.map((vm) => vm.machine.external_id)).toEqual([
      "DENESTER-01",
      "ENCAJADORA-01",
    ]);
    expect(vms[0].derivedStatus).toBe("ONLINE");
    expect(vms[0].processOrder).toBe(1);
    expect(vms[1].derivedStatus).toBe("CRITICAL_ERROR");
    expect(vms[1].criticalCount).toBe(1);
    expect(vms[1].errorCount).toBe(1);
    expect(vms[1].processOrder).toBe(2);
    // La crítica debe aparecer primero aunque sea anterior en el tiempo.
    expect(vms[1].activeAlarms[0].alarm_id).toBe(102);
  });
});
