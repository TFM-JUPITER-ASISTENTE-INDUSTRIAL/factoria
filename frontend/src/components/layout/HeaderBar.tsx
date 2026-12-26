import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Factory,
  Pause,
  Play,
  RefreshCw,
  Wifi,
  WifiOff,
} from "lucide-react";

import type { FactoryStatusResponse } from "../../types/plant";

interface HeaderBarProps {
  status: FactoryStatusResponse | null;
  criticalAlarmsCount: number;
  isConnected: boolean;
  isPaused: boolean;
  isRefreshing: boolean;
  lastUpdatedAt: Date | null;
  onTogglePause: () => void;
  onRefresh: () => void;
}

function formatTime(date: Date | null): string {
  if (!date) {
    return "--:--:--";
  }
  return date.toLocaleTimeString("es-ES", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function HeaderBar({
  status,
  criticalAlarmsCount,
  isConnected,
  isPaused,
  isRefreshing,
  lastUpdatedAt,
  onTogglePause,
  onRefresh,
}: HeaderBarProps) {
  return (
    <header className="rounded-2xl border border-[#24324A] bg-[#0F172A]/95 p-4 shadow-lg shadow-black/25 backdrop-blur">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        {/* Marca */}
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-[#1463FF] to-[#00D4FF] shadow-md shadow-[#1463FF]/30">
            <Factory className="h-6 w-6 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold tracking-tight text-slate-50">
                Factor<span className="text-[#00D4FF]">IA</span>
              </h1>
              <span className="rounded-full border border-[#1463FF]/40 bg-[#1463FF]/15 px-2 py-0.5 text-[10px] font-semibold tracking-wider text-sky-300 uppercase">
                HMI Planta
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Supervisión en vivo de línea de envasado · 5 estaciones en serie
            </p>
          </div>
        </div>

        {/* Controles y estado de enlace */}
        <div className="flex flex-wrap items-center gap-2.5">
          <div
            className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
              isConnected
                ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                : "border-red-500/40 bg-red-500/10 text-red-300"
            }`}
          >
            {isConnected ? (
              <Wifi className="h-3.5 w-3.5" />
            ) : (
              <WifiOff className="h-3.5 w-3.5" />
            )}
            <span>{isConnected ? "Conectado" : "Reconectando..."}</span>
          </div>

          <span className="rounded-lg border border-[#24324A] bg-[#0B1220] px-2.5 py-1.5 text-xs text-slate-300">
            Última lectura:{" "}
            <strong className="font-mono text-slate-100">
              {formatTime(lastUpdatedAt)}
            </strong>
          </span>

          <button
            type="button"
            onClick={onTogglePause}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
              isPaused
                ? "border-[#FF8A00]/50 bg-[#FF8A00]/15 text-orange-300 hover:bg-[#FF8A00]/25"
                : "border-[#24324A] bg-[#131E33] text-slate-200 hover:border-[#00D4FF]/50 hover:text-white"
            }`}
          >
            {isPaused ? (
              <>
                <Play className="h-3.5 w-3.5" />
                Reanudar
              </>
            ) : (
              <>
                <Pause className="h-3.5 w-3.5" />
                Pausar (5s)
              </>
            )}
          </button>

          <button
            type="button"
            onClick={onRefresh}
            disabled={isRefreshing}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#1463FF]/50 bg-[#1463FF]/20 px-3 py-1.5 text-xs font-semibold text-sky-200 transition hover:bg-[#1463FF]/35 disabled:opacity-60"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`}
            />
            Actualizar
          </button>
        </div>
      </div>

      {/* KPIs globales */}
      <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded-xl border border-[#24324A] bg-[#0B1220]/80 px-3.5 py-2.5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Total máquinas</span>
            <Factory className="h-4 w-4 text-[#00D4FF]" />
          </div>
          <p className="mt-1 text-2xl font-bold text-slate-50">
            {status?.total_machines ?? "—"}
          </p>
        </div>

        <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/20 px-3.5 py-2.5">
          <div className="flex items-center justify-between text-xs text-emerald-300/80">
            <span>Online</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-1 text-2xl font-bold text-emerald-300">
            {status?.machines_online ?? "—"}
          </p>
        </div>

        <div className="rounded-xl border border-[#FF8A00]/30 bg-orange-950/20 px-3.5 py-2.5">
          <div className="flex items-center justify-between text-xs text-orange-300/85">
            <span>En avería</span>
            <AlertTriangle className="h-4 w-4 text-[#FF8A00]" />
          </div>
          <p className="mt-1 text-2xl font-bold text-orange-300">
            {status?.machines_error ?? "—"}
          </p>
        </div>

        <div
          className={`rounded-xl border px-3.5 py-2.5 ${
            criticalAlarmsCount > 0
              ? "border-red-500/45 bg-red-950/25"
              : "border-[#24324A] bg-[#0B1220]/80"
          }`}
        >
          <div className="flex items-center justify-between text-xs text-slate-300/90">
            <span>Alarmas activas</span>
            <Activity
              className={`h-4 w-4 ${
                criticalAlarmsCount > 0 ? "text-red-400" : "text-[#00D4FF]"
              }`}
            />
          </div>
          <div className="mt-1 flex items-baseline gap-2">
            <p
              className={`text-2xl font-bold ${
                criticalAlarmsCount > 0 ? "text-red-300" : "text-slate-50"
              }`}
            >
              {status?.active_alarms_count ?? "—"}
            </p>
            {criticalAlarmsCount > 0 && (
              <span className="rounded bg-red-500/20 px-1.5 py-0.5 text-[10px] font-bold text-red-300 uppercase">
                {criticalAlarmsCount} crít.
              </span>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
