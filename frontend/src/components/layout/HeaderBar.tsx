import {
  Activity,
  AlertTriangle,
  Bot,
  CheckCircle2,
  Factory,
  Layers,
  MessageSquareCode,
  Pause,
  Play,
  RefreshCw,
  Wifi,
  WifiOff,
} from "lucide-react";

import type { FactoryStatusResponse } from "../../types/plant";

export type HmiTab = "plant" | "orchestration" | "copilot";

interface HeaderBarProps {
  status: FactoryStatusResponse | null;
  criticalAlarmsCount: number;
  isConnected: boolean;
  isPaused: boolean;
  isRefreshing: boolean;
  lastUpdatedAt: Date | null;
  activeTab: HmiTab;
  onSelectTab: (tab: HmiTab) => void;
  onTogglePause: () => void;
  onRefresh: () => void;
}

const NAV_TABS: Array<{
  id: HmiTab;
  label: string;
  badge?: string;
  icon: typeof Layers;
}> = [
  { id: "plant", label: "Planta en Vivo", icon: Layers },
  {
    id: "orchestration",
    label: "Orquestación · HITL",
    badge: "JUP-12",
    icon: Bot,
  },
  {
    id: "copilot",
    label: "Copiloto IA",
    badge: "JUP-13",
    icon: MessageSquareCode,
  },
];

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
  activeTab,
  onSelectTab,
  onTogglePause,
  onRefresh,
}: HeaderBarProps) {
  return (
    <header className="shrink-0 rounded-2xl border border-[#24324A] bg-[#0F172A]/95 p-3 shadow-lg shadow-black/25 backdrop-blur">
      {/* Fila superior: Marca + Navegación Topbar + Controles */}
      <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
        {/* Marca */}
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#1463FF] to-[#00D4FF] shadow-md shadow-[#1463FF]/30">
            <Factory className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-slate-50">
                Factor<span className="text-[#00D4FF]">IA</span>
              </h1>
              <span className="rounded-full border border-[#1463FF]/40 bg-[#1463FF]/15 px-2 py-0.5 text-[10px] font-semibold tracking-wider text-sky-300 uppercase">
                HMI
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              5 estaciones en serie
            </p>
          </div>
        </div>

        {/* Topbar de navegación por zonas */}
        <nav
          aria-label="Zonas HMI"
          className="flex flex-wrap items-center gap-1.5 rounded-xl border border-[#1E293B] bg-[#0B1220] p-1"
        >
          {NAV_TABS.map((tab) => {
            const Icon = tab.icon;
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => onSelectTab(tab.id)}
                aria-current={isActive ? "page" : undefined}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  isActive
                    ? "bg-[#1463FF] text-white shadow-sm shadow-[#1463FF]/40"
                    : "text-slate-300 hover:bg-[#131E33] hover:text-white"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{tab.label}</span>
                {tab.badge && (
                  <span
                    className={`rounded px-1.5 py-0.5 font-mono text-[9px] font-bold ${
                      isActive
                        ? "bg-white/20 text-white"
                        : "bg-[#131E33] text-slate-400"
                    }`}
                  >
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Controles y estado de enlace */}
        <div className="flex flex-wrap items-center gap-2">
          <div
            className={`inline-flex items-center gap-1.5 rounded-lg border px-2 py-1 text-[11px] font-medium ${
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
            <span>{isConnected ? "Online" : "Reconectando..."}</span>
          </div>

          <span className="rounded-lg border border-[#24324A] bg-[#0B1220] px-2 py-1 text-[11px] text-slate-300">
            <strong className="font-mono text-slate-100">
              {formatTime(lastUpdatedAt)}
            </strong>
          </span>

          <button
            type="button"
            onClick={onTogglePause}
            className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
              isPaused
                ? "border-[#FF8A00]/50 bg-[#FF8A00]/15 text-orange-300 hover:bg-[#FF8A00]/25"
                : "border-[#24324A] bg-[#131E33] text-slate-200 hover:border-[#00D4FF]/50 hover:text-white"
            }`}
          >
            {isPaused ? (
              <>
                <Play className="h-3 w-3" />
                Reanudar
              </>
            ) : (
              <>
                <Pause className="h-3 w-3" />
                Pausar (5s)
              </>
            )}
          </button>

          <button
            type="button"
            onClick={onRefresh}
            disabled={isRefreshing}
            className="inline-flex items-center gap-1 rounded-lg border border-[#1463FF]/50 bg-[#1463FF]/20 px-2.5 py-1 text-[11px] font-semibold text-sky-200 transition hover:bg-[#1463FF]/35 disabled:opacity-60"
          >
            <RefreshCw
              className={`h-3 w-3 ${isRefreshing ? "animate-spin" : ""}`}
            />
            Actualizar
          </button>
        </div>
      </div>

      {/* KPIs globales compactos */}
      <div className="mt-2.5 grid grid-cols-2 gap-2.5 lg:grid-cols-4">
        <div className="flex items-center justify-between rounded-xl border border-[#24324A] bg-[#0B1220]/80 px-3 py-1.5">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Factory className="h-3.5 w-3.5 text-[#00D4FF]" />
            <span>Total máquinas</span>
          </div>
          <p className="text-lg font-bold text-slate-50">
            {status?.total_machines ?? "—"}
          </p>
        </div>

        <div className="flex items-center justify-between rounded-xl border border-emerald-500/25 bg-emerald-950/20 px-3 py-1.5">
          <div className="flex items-center gap-2 text-xs text-emerald-300/85">
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
            <span>Online</span>
          </div>
          <p className="text-lg font-bold text-emerald-300">
            {status?.machines_online ?? "—"}
          </p>
        </div>

        <div className="flex items-center justify-between rounded-xl border border-[#FF8A00]/30 bg-orange-950/20 px-3 py-1.5">
          <div className="flex items-center gap-2 text-xs text-orange-300/85">
            <AlertTriangle className="h-3.5 w-3.5 text-[#FF8A00]" />
            <span>En avería</span>
          </div>
          <p className="text-lg font-bold text-orange-300">
            {status?.machines_error ?? "—"}
          </p>
        </div>

        <div
          className={`flex items-center justify-between rounded-xl border px-3 py-1.5 ${
            criticalAlarmsCount > 0
              ? "border-red-500/45 bg-red-950/25"
              : "border-[#24324A] bg-[#0B1220]/80"
          }`}
        >
          <div className="flex items-center gap-2 text-xs text-slate-300/90">
            <Activity
              className={`h-3.5 w-3.5 ${
                criticalAlarmsCount > 0 ? "text-red-400" : "text-[#00D4FF]"
              }`}
            />
            <span>Alarmas activas</span>
          </div>
          <div className="flex items-center gap-1.5">
            {criticalAlarmsCount > 0 && (
              <span className="rounded bg-red-500/20 px-1.5 py-0.5 text-[10px] font-bold text-red-300 uppercase">
                {criticalAlarmsCount} crít.
              </span>
            )}
            <p
              className={`text-lg font-bold ${
                criticalAlarmsCount > 0 ? "text-red-300" : "text-slate-50"
              }`}
            >
              {status?.active_alarms_count ?? "—"}
            </p>
          </div>
        </div>
      </div>
    </header>
  );
}
