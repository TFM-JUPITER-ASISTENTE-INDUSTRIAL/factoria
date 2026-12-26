import { MessageSquareCode, Sparkles } from "lucide-react";

export function CopilotPlaceholder() {
  return (
    <section className="flex min-h-0 flex-1 flex-col justify-between rounded-2xl border border-dashed border-[#334155] bg-[#0F172A]/70 p-6">
      <div>
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <MessageSquareCode className="h-4 w-4 text-[#1463FF]" />
            <h2 className="text-sm font-bold tracking-wide text-slate-100 uppercase">
              Zona 3 · Copiloto Conversacional (SSE)
            </h2>
          </div>
          <span className="rounded-full border border-[#24324A] bg-[#0B1220] px-2 py-0.5 font-mono text-[10px] font-semibold text-slate-400">
            JUP-13
          </span>
        </div>
        <p className="mt-2 text-xs leading-relaxed text-slate-400">
          Contenedor preparado para el chat técnico en streaming{" "}
          <strong className="text-slate-200">Server-Sent Events</strong>,
          citas del catálogo de procedimientos, checklist de seguridad LOTO y
          confirmación humana previa al cierre.
        </p>
      </div>

      <div className="mt-4 flex items-center gap-2 rounded-xl border border-[#1E293B] bg-[#0B1220]/70 px-3 py-2 text-[11px] text-slate-400">
        <Sparkles className="h-4 w-4 shrink-0 text-[#00D4FF]" />
        <span>
          Streaming sin buffering habilitado en Nginx para{" "}
          <code className="font-mono text-sky-300">/api/assistant/chat/stream</code>
        </span>
      </div>
    </section>
  );
}
