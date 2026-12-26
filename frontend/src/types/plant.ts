/**
 * Contratos TypeScript espejo de los schemas Pydantic de plant-api (src/api/schemas/).
 */

export type MachineStatus = "ONLINE" | "ERROR" | "MAINTENANCE";

export type AlarmStatus = "ACTIVE" | "SOLVED";

export type DerivedMachineStatus =
  | "ONLINE"
  | "ERROR"
  | "CRITICAL_ERROR"
  | "MAINTENANCE";

export interface AlarmDefinitionResponse {
  definition_id: number;
  external_alarm_id: string;
  machine_id: number;
  sensor_id: number | null;
  alarm_code: string;
  sensor_type: string | null;
  alarm_name: string;
  tag_id: string;
  component: string | null;
  severity: string;
  description: string | null;
  probable_causes: string[] | null;
  immediate_safety_actions: string[] | null;
  resolution_steps: string[] | null;
  reset_conditions: string[] | null;
  restart_validation: string[] | null;
  required_profile: string | null;
  loto_required: boolean | null;
  estimated_downtime_minutes: number | null;
}

export interface SensorResponse {
  sensor_id: number | null;
  name: string;
  sensor_type: string | null;
  failure_probability: number;
  current_errors: string[];
  definitions: AlarmDefinitionResponse[];
}

export interface PLCResponse {
  plc_id: number | null;
  machine_id: intOrNull;
}

type intOrNull = number | null;

export interface MachineResponse {
  machine_id: number | null;
  external_id: string | null;
  name: string;
  status: MachineStatus;
  plc: PLCResponse;
  sensors: SensorResponse[];
}

export interface AlarmResponse {
  alarm_id: number;
  sensor_id: number | null;
  machine_id: number;
  machine_name: string | null;
  machine_external_id: string | null;
  sensor_name: string | null;
  sensor_type: string | null;
  alarm_definition_id: number | null;
  external_alarm_id: string | null;
  error_code: string;
  alarm_name: string | null;
  tag_id: string | null;
  severity: string | null;
  component: string | null;
  status: AlarmStatus;
  triggered_at: string;
  resolved_at: string | null;
}

export interface FactoryStatusResponse {
  total_machines: number;
  machines_online: number;
  machines_error: number;
  active_alarms_count: number;
}

export interface MachineViewModel {
  machine: MachineResponse;
  activeAlarms: AlarmResponse[];
  derivedStatus: DerivedMachineStatus;
  criticalCount: number;
  errorCount: number;
  processOrder: number;
}
