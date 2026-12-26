import type {
  AlarmResponse,
  FactoryStatusResponse,
  MachineResponse,
} from "../types/plant";

const PLANT_API_BASE = "/api/plant";

export class PlantApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "PlantApiError";
    this.status = status;
  }
}

async function fetchJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${PLANT_API_BASE}${path}`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });

  if (!response.ok) {
    throw new PlantApiError(
      `Error ${response.status} al consultar ${path}`,
      response.status,
    );
  }

  return (await response.json()) as T;
}

export function getFactoryStatus(
  signal?: AbortSignal,
): Promise<FactoryStatusResponse> {
  return fetchJson<FactoryStatusResponse>("/status", signal);
}

export function getMachines(signal?: AbortSignal): Promise<MachineResponse[]> {
  return fetchJson<MachineResponse[]>("/machines", signal);
}

export function getActiveAlarms(signal?: AbortSignal): Promise<AlarmResponse[]> {
  return fetchJson<AlarmResponse[]>("/alarms?status=ACTIVE", signal);
}
