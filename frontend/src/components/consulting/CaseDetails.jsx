import { useState } from "react";
import { ChevronDown, Info } from "lucide-react";

const fmt = (d) => d.split("-").reverse().slice(0, 2).join("/");

export const CaseDetails = ({ selected, summary, credits, children }) => {
  const [open, setOpen] = useState(false);
  const route = selected.route?.stages?.length ? selected.route : null;
  const next = summary?.next_event;
  const parts = [];
  if (route) parts.push(`Etapa ${route.current + 1} de ${route.stages.length}`);
  if (next) parts.push(next.overdue ? "Plazo vencido" : `Plazo ${fmt(next.date)}`);
  if (credits != null) parts.push(`${credits} créditos`);
  const alert = next?.overdue;

  return (
    <div className="relative shrink-0 lg:static">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        data-testid="case-details-toggle"
        className="lg:hidden shrink-0 w-full bg-white border-b border-slate-200 px-3 py-2 flex items-center gap-2 text-left text-xs hover:bg-slate-50 transition-colors"
      >
        <Info size={13} className={`shrink-0 ${alert ? "text-red-600" : "text-[#0284C7]"}`} />
        <span className={`min-w-0 flex-1 truncate font-semibold ${alert ? "text-red-600" : "text-[#0F172A]"}`} data-testid="case-details-summary">
          {parts.join(" · ") || "Detalles del caso"}
        </span>
        <span className="shrink-0 text-[11px] font-semibold text-[#0284C7]">{open ? "Ocultar" : "Ver detalles"}</span>
        <ChevronDown size={14} className={`shrink-0 text-slate-400 transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      <div
        className={`lg:static lg:block lg:max-h-none lg:overflow-visible lg:shadow-none ${open ? "absolute inset-x-0 top-full z-20 max-h-[50dvh] overflow-y-auto shadow-lg bg-white" : "hidden"}`}
        data-testid="case-details"
      >
        {children}
      </div>
    </div>
  );
};
