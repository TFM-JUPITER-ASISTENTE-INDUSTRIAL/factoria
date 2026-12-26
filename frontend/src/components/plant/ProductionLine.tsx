import { ArrowRight, Layers } from "lucide-react";

import type { MachineViewModel } from "../../types/plant";
import { MachineCard } from "./MachineCard";

interface ProductionLineProps {
  machines: MachineViewModel[];
  selectedMachineId: number | null;
  onSelectMachine: (machineId: number | null) => void;
}

export function ProductionLine({
  machines,
  selectedMachineId,
  onSelectMachine,
}: ProductionLineProps) {
  return (
    <section className="shrink-0 rounded-2xl border border-[#24324A] bg-[#0F172A] p-3.5 shadow-md shadow-black/20">
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-[#00D4FF]" />
          <h2 className="text-xs font-bold tracking-wide text-slate-100 uppercase">
            Línea de Producción en Vivo
          </h2>
        </div>
        <span className="text-[11px] text-slate-400">
          Haz clic en una estación para inspeccionar alarmas activas y sensores
        </span>
      </div>

      {machines.length === 0 ? (
        <div className="rounded-xl border border-dashed border-[#334155] bg-[#0B1220]/60 py-10 text-center text-sm text-slate-400">
          Sin máquinas disponibles todavía desde{" "}
          <code className="font-mono text-sky-300">/api/plant/machines</code>.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:flex xl:items-stretch xl:gap-2">
          {machines.map((vm, index) => (
            <div
              key={vm.machine.machine_id ?? vm.machine.external_id ?? index}
              className="flex items-center gap-2 xl:flex-1"
            >
              <div className="w-full">
                <MachineCard
                  viewModel={vm}
                  isSelected={
                    vm.machine.machine_id !== null &&
                    vm.machine.machine_id === selectedMachineId
                  }
                  onSelect={() => onSelectMachine(vm.machine.machine_id)}
                />
              </div>
              {index < machines.length - 1 && (
                <ArrowRight className="hidden h-4 w-4 shrink-0 text-[#00D4FF]/60 xl:block" />
              )}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
