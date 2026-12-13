import { useState } from "react";
import { Check, ChevronDown, MapPin, Route } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";

export const CaseRoute = ({ selected, onChanged }) => {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const route = selected.route;
  if (!route) return null;
  if (!route.stages.length)
    return (
      <div className="bg-white border-b border-slate-200 px-3 sm:px-5 py-2 text-xs text-slate-500 flex items-center gap-2" data-testid="case-route-undefined">
        <Route size={13} className="text-[#0284C7] shrink-0" />
        Tipo de caso por definir: cuéntale tu situación al agente y te propondrá la ruta del trámite.
      </div>
    );
  const { stages, current } = route;

  const move = async (index) => {
    setBusy(true);
    try {
      await api.put(`/cases/${selected.id}/stage`, { stage: index });
      toast.success(`Etapa actual: ${stages[index].title}`);
      onChanged();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="shrink-0 bg-white border-b border-slate-200" data-testid="case-route">
      <button type="button" onClick={() => setOpen(!open)} data-testid="case-route-toggle" className="w-full px-3 sm:px-5 py-2 flex items-center gap-3 text-left hover:bg-slate-50 transition-colors">
        <Route size={14} className="text-[#0284C7] shrink-0" />
        <span className="min-w-0 flex-1">
          <span className="block text-[10px] uppercase tracking-wider font-semibold text-slate-500">
            Ruta del caso · {route.label} · etapa {current + 1} de {stages.length}
          </span>
          <span className="block text-xs font-semibold text-[#0F172A] truncate" data-testid="case-route-current">Estás aquí: {stages[current].title}</span>
        </span>
        <span className="hidden sm:flex items-center gap-1 shrink-0" aria-hidden="true">
          {stages.map((s, i) => (
            <span key={s.key} className={`h-1.5 w-6 rounded-full ${i < current ? "bg-emerald-500" : i === current ? "bg-[#0284C7]" : "bg-slate-200"}`} />
          ))}
        </span>
        <ChevronDown size={14} className={`text-slate-400 shrink-0 transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <ol className="px-3 sm:px-5 pb-3 pt-1 space-y-2 max-h-[38vh] overflow-y-auto" data-testid="case-route-stages">
          {stages.map((s, i) => (
            <li key={s.key} className="flex items-start gap-3" data-testid={`case-route-stage-${s.key}`} data-state={i < current ? "done" : i === current ? "current" : "next"}>
              <span className={`shrink-0 mt-0.5 w-5 h-5 rounded-full text-[10px] font-bold flex items-center justify-center ${i < current ? "bg-emerald-500 text-white" : i === current ? "bg-[#0284C7] text-white" : "bg-slate-200 text-slate-500"}`}>
                {i < current ? <Check size={11} /> : i + 1}
              </span>
              <span className="min-w-0 flex-1">
                <span className={`block text-xs font-semibold ${i === current ? "text-[#0284C7]" : "text-[#0F172A]"}`}>
                  {s.title}
                  {i === current && <span className="ml-2 inline-flex items-center gap-1 text-[10px] uppercase tracking-wider"><MapPin size={10} /> Estás aquí</span>}
                </span>
                <span className="block text-[11px] text-slate-500 leading-relaxed">{s.desc}</span>
              </span>
              {i !== current && (
                <button type="button" disabled={busy} onClick={() => move(i)} data-testid={`case-route-move-${s.key}`} className="shrink-0 text-[11px] font-semibold text-slate-400 hover:text-[#0284C7] disabled:opacity-50 transition-colors">
                  Estoy aquí
                </button>
              )}
            </li>
          ))}
          <li className="text-[11px] text-slate-400 pl-8">El agente te propondrá avanzar de etapa cuando tus documentos lo demuestren. También puedes marcarla tú.</li>
        </ol>
      )}
    </div>
  );
};
