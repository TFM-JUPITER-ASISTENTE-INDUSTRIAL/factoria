import { Bot, ShieldCheck } from "lucide-react";

export function OrchestrationPlaceholder() {
  return (
    <section className="flex min-h-0 flex-1 flex-col justify-between rounded-2xl border border-dashed border-[#334155] bg-[#0F172A]/70 p-6">
      <div>
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-[#00D4FF]" />
            <h2 className="text-sm font-bold tracking-wide text-slate-100 uppercase">
              Zona 2 · Centro de Orquestación y HITL
            </h2>
          </div>
          <span className="rounded-full border border-[#24324A] bg-[#0B1220] px-2 py-0.5 font-mono text-[10px] font-semibold text-slate-400">
            JUP-12
          </span>
        </div>
        <p className="mt-2 text-xs leading-relaxed text-slate-400">
          Contenedor preparado para el selector de modo{" "}
          <strong className="text-slate-200">
            Copiloto / Simulación Autónoma
          </strong>
          , tarjetas de subagentes por perfil técnico y bandeja de aprobación
          humana obligatoria para alarmas{" "}
          <code className="font-mono text-red-300">CRITICAL_ERROR</code>.
        </p>
      </div>

      <div className="mt-4 flex items-center gap-2 rounded-xl border border-[#1E293B] bg-[#0B1220]/70 px-3 py-2 text-[11px] text-slate-400">
        <ShieldCheck className="h-4 w-4 shrink-0 text-[#1463FF]" />
        <span>
          Proxy listo en <code className="font-mono text-sky-300">/api/assistant/</code>
        </span>
      </div>
    </section>
  );
}
