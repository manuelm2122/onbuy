import { BookOpenText, CalendarClock, ListChecks, Wallet } from "lucide-react";

const fmt = (d) => d.split("-").reverse().join("/");
const money = (v) => Math.abs(v).toLocaleString("es-PE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const CaseSummary = ({ summary, symbol, onOpen }) => {
  if (!summary) return null;
  const { next_event: next, ledger, checklist, facts, events_pending: pending } = summary;
  if (!next && !ledger.count && !checklist.total && !facts) return null;
  const chips = [
    {
      key: "timeline", icon: CalendarClock, label: next?.overdue ? "Plazo vencido" : "Próximo plazo", alert: next?.overdue,
      value: next ? `${fmt(next.date)} · ${next.title}` : "Sin plazos", extra: pending > 1 ? `+${pending - 1} más` : "",
    },
    {
      key: "ledger", icon: Wallet, label: ledger.saldo < 0 ? "Saldo a favor" : "Saldo pendiente",
      value: ledger.count ? `${symbol} ${money(ledger.saldo)}` : "Sin movimientos", extra: ledger.count ? `${ledger.count} mov.` : "",
    },
    {
      key: "checklist", icon: ListChecks, label: "Requisitos",
      value: checklist.total ? `${checklist.done} de ${checklist.total} listos` : "Sin checklist", extra: checklist.label,
    },
    { key: "facts", icon: BookOpenText, label: "Cronología", value: facts ? `${facts} hecho${facts === 1 ? "" : "s"}` : "Sin hechos", extra: "" },
  ];
  return (
    <div className="shrink-0 bg-white border-b border-slate-200 px-3 sm:px-5 py-2 flex gap-2 overflow-x-auto" data-testid="case-summary">
      {chips.map((c) => (
        <button
          key={c.key}
          type="button"
          onClick={() => onOpen(c.key)}
          data-testid={`case-summary-${c.key}`}
          title={`${c.label}: ${c.value}${c.extra ? ` (${c.extra})` : ""}`}
          className={`shrink-0 max-w-[240px] text-left border px-3 py-1.5 transition-colors hover:border-[#0284C7] ${c.alert ? "border-red-300 bg-red-50" : "border-slate-200 bg-slate-50"}`}
        >
          <span className={`flex items-center gap-1.5 text-[10px] uppercase tracking-wider font-semibold ${c.alert ? "text-red-600" : "text-slate-500"}`}>
            <c.icon size={12} className={c.alert ? "text-red-600" : "text-[#0284C7]"} /> {c.label}
          </span>
          <span className="block text-xs font-semibold text-[#0F172A] truncate mt-0.5" data-testid={`case-summary-${c.key}-value`}>{c.value}</span>
          {c.extra && <span className="block text-[10px] text-slate-400 truncate">{c.extra}</span>}
        </button>
      ))}
    </div>
  );
};
