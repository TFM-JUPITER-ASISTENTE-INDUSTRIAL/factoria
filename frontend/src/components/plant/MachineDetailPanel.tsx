import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Cpu,
  ShieldAlert,
} from "lucide-react";

import type { MachineViewModel } from "../../types/plant";
import { isCriticalSeverity } from "../../utils/plantStatus";

interface MachineDetailPanelProps {
  viewModel: MachineViewModel | null;
}

function formatDateTime(iso: string): string {
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) {
    return iso;
  }
  return parsed.toLocaleString("es-ES", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function MachineDetailPanel({ viewModel }: MachineDetailPanelProps) {
  if (!viewModel) {
    return null;
  }

  const { machine, activeAlarms, derivedStatus } = viewModel;

  return (
    <section className="flex min-h-0 flex-1 flex-col rounded-2xl border border-[#24324A] bg-[#0F172A] p-3.5 shadow-md shadow-black/20">
      <div className="mb-3 flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[#1E293B] pb-2.5">
        <div>
          <h3 className="text-base font-bold text-slate-50">
            {machine.name}{" "}
            <span className="ml-1 font-mono text-xs font-medium text-[#00D4FF]">
              {machine.external_id ?? `ID-${machine.machine_id ?? "?"}`}
            </span>
          </h3>
          <p className="text-xs text-slate-400">
            PLC #{machine.plc.plc_id ?? "—"} · {machine.sensors.length} sensores
            agrupados · Estado visual:{" "}
            <strong className="text-slate-200">{derivedStatus}</strong>
          </p>
        </div>
        <span className="rounded-lg border border-[#24324A] bg-[#0B1220] px-2.5 py-1 text-xs text-slate-300">
          {activeAlarms.length} alarma{activeAlarms.length === 1 ? "" : "s"}{" "}
          activa{activeAlarms.length === 1 ? "" : "s"}
        </span>
      </div>

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-3.5 lg:grid-cols-2">
        {/* Alarmas Activas */}
        <div className="flex min-h-0 flex-col rounded-xl border border-[#1E293B] bg-[#0B1220]/70 p-3">
          <div className="mb-2.5 flex shrink-0 items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-[#FF8A00]" />
            <h4 className="text-xs font-bold tracking-wider text-slate-200 uppercase">
              Alarmas Activas
            </h4>
          </div>

          {activeAlarms.length === 0 ? (
            <div className="flex items-center gap-2.5 rounded-lg border border-emerald-500/25 bg-emerald-500/10 p-3 text-xs text-emerald-200">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
              <span>
                Estación operando con normalidad. No hay alarmas activas en este
                momento.
              </span>
            </div>
          ) : (
            <div className="min-h-0 flex-1 space-y-2.5 overflow-y-auto pr-1">
              {activeAlarms.map((alarm) => {
                const critical = isCriticalSeverity(alarm.severity);
                return (
                  <article
                    key={alarm.alarm_id}
                    className={`rounded-lg border p-3 ${
                      critical
                        ? "border-red-500/50 bg-red-950/25"
                        : "border-[#FF8A00]/40 bg-orange-950/20"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        {critical ? (
                          <AlertOctagon className="h-4 w-4 shrink-0 text-red-400" />
                        ) : (
                          <AlertTriangle className="h-4 w-4 shrink-0 text-[#FF8A00]" />
                        )}
                        <span className="font-mono text-xs font-bold text-slate-100">
                          {alarm.error_code}
                        </span>
                      </div>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                          critical
                            ? "bg-red-500/25 text-red-200"
                            : "bg-[#FF8A00]/25 text-orange-200"
                        }`}
                      >
                        {alarm.severity ?? "ERROR"}
                      </span>
                    </div>

                    <p className="mt-1.5 text-xs font-semibold text-slate-100">
                      {alarm.alarm_name ?? "Alarma sin descripción"}
                    </p>

                    <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-400">
                      {alarm.component && (
                        <span>Componente: {alarm.component}</span>
                      )}
                      {alarm.sensor_name && (
                        <span>Sensor: {alarm.sensor_name}</span>
                      )}
                      <span className="inline-flex items-center gap-1 font-mono">
                        <Clock className="h-3 w-3" />
                        {formatDateTime(alarm.triggered_at)}
                      </span>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>

        {/* Sensores de la máquina */}
        <div className="flex min-h-0 flex-col rounded-xl border border-[#1E293B] bg-[#0B1220]/70 p-3">
          <div className="mb-2.5 flex shrink-0 items-center gap-2">
            <Cpu className="h-4 w-4 text-[#00D4FF]" />
            <h4 className="text-xs font-bold tracking-wider text-slate-200 uppercase">
              Sensores ({machine.sensors.length})
            </h4>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto rounded-lg border border-[#1E293B]">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-[#131E33] text-[10px] font-bold tracking-wider text-slate-300 uppercase">
                <tr>
                  <th className="px-3 py-2">Sensor</th>
                  <th className="px-3 py-2">Tipo</th>
                  <th className="px-3 py-2 text-right">Catálogo</th>
                  <th className="px-3 py-2 text-right">Estado</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E293B]">
                {machine.sensors.map((sensor) => {
                  const hasError = sensor.current_errors.length > 0;
                  return (
                    <tr
                      key={sensor.sensor_id ?? sensor.name}
                      className={hasError ? "bg-orange-950/15" : ""}
                    >
                      <td className="px-3 py-2 font-medium text-slate-100">
                        {sensor.name}
                      </td>
                      <td className="px-3 py-2 font-mono text-[11px] text-slate-400">
                        {sensor.sensor_type ?? "—"}
                      </td>
                      <td className="px-3 py-2 text-right text-slate-300">
                        {sensor.definitions.length}
                      </td>
                      <td className="px-3 py-2 text-right">
                        {hasError ? (
                          <span className="rounded bg-[#FF8A00]/20 px-1.5 py-0.5 text-[10px] font-bold text-orange-300">
                            {sensor.current_errors.length} err.
                          </span>
                        ) : (
                          <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-bold text-emerald-300">
                            OK
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
}
