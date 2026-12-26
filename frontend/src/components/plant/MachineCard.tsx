import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Wrench,
} from "lucide-react";

import type { DerivedMachineStatus, MachineViewModel } from "../../types/plant";

interface MachineCardProps {
  viewModel: MachineViewModel;
  isSelected: boolean;
  onSelect: () => void;
}

const STATUS_STYLES: Record<
  DerivedMachineStatus,
  {
    label: string;
    cardBorder: string;
    badge: string;
    dot: string;
    icon: typeof CheckCircle2;
  }
> = {
  ONLINE: {
    label: "ONLINE",
    cardBorder: "border-emerald-500/30 hover:border-emerald-400/60",
    badge: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
    dot: "bg-emerald-400",
    icon: CheckCircle2,
  },
  ERROR: {
    label: "ERROR",
    cardBorder: "border-[#FF8A00]/45 hover:border-[#FF8A00]/80",
    badge: "border-[#FF8A00]/50 bg-[#FF8A00]/15 text-orange-300",
    dot: "bg-[#FF8A00]",
    icon: AlertTriangle,
  },
  CRITICAL_ERROR: {
    label: "CRITICAL_ERROR",
    cardBorder: "border-red-500/65 hover:border-red-400",
    badge: "border-red-500/60 bg-red-500/20 text-red-300",
    dot: "bg-red-500 animate-pulse",
    icon: AlertOctagon,
  },
  MAINTENANCE: {
    label: "MAINTENANCE",
    cardBorder: "border-sky-500/35 hover:border-sky-400/70",
    badge: "border-sky-500/40 bg-sky-500/15 text-sky-300",
    dot: "bg-sky-400",
    icon: Wrench,
  },
};

export function MachineCard({
  viewModel,
  isSelected,
  onSelect,
}: MachineCardProps) {
  const { machine, derivedStatus, criticalCount, errorCount, processOrder } =
    viewModel;
  const style = STATUS_STYLES[derivedStatus];
  const StatusIcon = style.icon;
  const totalAlarms = criticalCount + errorCount;

  return (
    <button
      type="button"
      onClick={onSelect}
      className={`group flex w-full flex-col justify-between rounded-xl border bg-[#0B1220]/90 p-3.5 text-left transition ${
        isSelected
          ? "border-[#00D4FF] ring-2 ring-[#1463FF]/50 shadow-lg shadow-[#1463FF]/20"
          : style.cardBorder
      }`}
    >
      <div>
        <div className="flex items-center justify-between gap-2">
          <span className="font-mono text-[11px] font-bold text-slate-400">
            ESTACIÓN {String(processOrder).padStart(2, "0")}
          </span>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[10px] font-bold tracking-wide ${style.badge}`}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
            {derivedStatus === "CRITICAL_ERROR" ? "CRÍTICO" : style.label}
          </span>
        </div>

        <h3 className="mt-2.5 truncate text-sm font-bold text-slate-50 group-hover:text-white">
          {machine.name}
        </h3>
        <p className="mt-0.5 font-mono text-[11px] text-slate-400">
          {machine.external_id ?? `ID-${machine.machine_id ?? "?"}`}
        </p>
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-[#1E293B] pt-2.5 text-xs">
        <span className="inline-flex items-center gap-1 text-slate-300">
          <Cpu className="h-3.5 w-3.5 text-[#00D4FF]" />
          {machine.sensors.length} sens.
        </span>

        <span
          className={`inline-flex items-center gap-1 font-semibold ${
            criticalCount > 0
              ? "text-red-300"
              : totalAlarms > 0
                ? "text-orange-300"
                : "text-emerald-300"
          }`}
        >
          <StatusIcon className="h-3.5 w-3.5" />
          {totalAlarms === 0
            ? "Sin alarmas"
            : `${totalAlarms} activa${totalAlarms === 1 ? "" : "s"}`}
        </span>
      </div>
    </button>
  );
}
