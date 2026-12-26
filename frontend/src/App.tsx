import { AlertTriangle, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { HeaderBar } from "./components/layout/HeaderBar";
import { CopilotPlaceholder } from "./components/placeholders/CopilotPlaceholder";
import { OrchestrationPlaceholder } from "./components/placeholders/OrchestrationPlaceholder";
import { MachineDetailPanel } from "./components/plant/MachineDetailPanel";
import { ProductionLine } from "./components/plant/ProductionLine";
import { usePlantLive } from "./hooks/usePlantLive";
import { isCriticalSeverity } from "./utils/plantStatus";

export default function App() {
  const {
    factoryStatus,
    machines,
    activeAlarms,
    isLoading,
    isRefreshing,
    isConnected,
    isPaused,
    error,
    lastUpdatedAt,
    togglePause,
    refreshNow,
  } = usePlantLive(5000);

  const [selectedMachineId, setSelectedMachineId] = useState<number | null>(
    null,
  );

  // Selección inicial inteligente: primera máquina crítica, luego con error, luego la primera de la línea.
  useEffect(() => {
    if (machines.length === 0) {
      return;
    }
    const stillExists = machines.some(
      (vm) =>
        vm.machine.machine_id !== null &&
        vm.machine.machine_id === selectedMachineId,
    );
    if (stillExists) {
      return;
    }
    const defaultVm =
      machines.find((vm) => vm.derivedStatus === "CRITICAL_ERROR") ??
      machines.find((vm) => vm.derivedStatus === "ERROR") ??
      machines[0];
    setSelectedMachineId(defaultVm.machine.machine_id);
  }, [machines, selectedMachineId]);

  const selectedViewModel =
    machines.find(
      (vm) =>
        vm.machine.machine_id !== null &&
        vm.machine.machine_id === selectedMachineId,
    ) ?? null;

  const criticalAlarmsCount = activeAlarms.filter((alarm) =>
    isCriticalSeverity(alarm.severity),
  ).length;

  return (
    <div className="mx-auto flex min-h-screen max-w-[1440px] flex-col gap-4 px-4 py-4 md:px-6 md:py-5">
      <HeaderBar
        status={factoryStatus}
        criticalAlarmsCount={criticalAlarmsCount}
        isConnected={isConnected}
        isPaused={isPaused}
        isRefreshing={isRefreshing}
        lastUpdatedAt={lastUpdatedAt}
        onTogglePause={togglePause}
        onRefresh={refreshNow}
      />

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2.5 rounded-xl border border-red-500/40 bg-red-950/35 px-4 py-2.5 text-xs text-red-200"
        >
          <AlertTriangle className="h-4 w-4 shrink-0 text-red-400" />
          <span>
            <strong>Sin conexión con plant-api:</strong> {error}. Se conservan
            los últimos datos válidos y se reintentará automáticamente.
          </span>
        </div>
      )}

      {isLoading ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-3 rounded-2xl border border-[#24324A] bg-[#0F172A]/80 py-20 text-slate-300">
          <Loader2 className="h-7 w-7 animate-spin text-[#00D4FF]" />
          <p className="text-sm font-medium">
            Cargando estado inicial de planta...
          </p>
        </div>
      ) : (
        <>
          <ProductionLine
            machines={machines}
            selectedMachineId={selectedMachineId}
            onSelectMachine={setSelectedMachineId}
          />

          <MachineDetailPanel viewModel={selectedViewModel} />

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <OrchestrationPlaceholder />
            <CopilotPlaceholder />
          </div>
        </>
      )}
    </div>
  );
}
