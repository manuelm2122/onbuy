import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Info, Loader2, Search, X } from "lucide-react";

export const CARD = "bg-white border border-slate-200 rounded-lg";
export const THEAD = "bg-slate-50 text-slate-500 text-left border-b border-slate-200";
export const TH = "px-4 sm:px-5 py-3 font-semibold text-[11px] tracking-wider uppercase whitespace-nowrap";
export const TD = "px-4 sm:px-5 py-4 align-top";
export const TR = "border-t border-slate-100 hover:bg-slate-50/60 transition-colors";
export const BTN_PRIMARY = "inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold px-4 py-2.5 rounded-full text-sm transition-colors";
export const BTN_GHOST = "inline-flex items-center justify-center gap-2 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-60 text-slate-600 font-semibold px-4 py-2.5 rounded-full text-sm transition-colors";
export const ICON_BTN = "p-2 text-slate-400 hover:text-[#0284C7] disabled:opacity-40 transition-colors";
export const ICON_BTN_DANGER = "p-2 text-slate-400 hover:text-red-600 disabled:opacity-40 transition-colors";

const norm = (v) => (v ?? "").toString().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
export const matches = (query, ...values) => {
  const q = norm(query.trim());
  return !q || values.some((v) => norm(v).includes(q));
};

export const useParamFilter = (fallback) => {
  const [params] = useSearchParams();
  return useState(params.get("f") || fallback);
};

export const Section = ({ children, className = "", ...rest }) => (
  <div className={`${CARD} overflow-hidden ${className}`} {...rest}>{children}</div>
);

export const Toolbar = ({ children }) => (
  <div className="p-4 sm:p-5 border-b border-slate-200 flex flex-col gap-3">{children}</div>
);

export const ToolbarRow = ({ children }) => (
  <div className="flex flex-col sm:flex-row sm:items-center gap-3">{children}</div>
);

export const SearchInput = ({ value, onChange, placeholder = "Buscar…", testId }) => (
  <div className="relative flex-1 min-w-0">
    <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none" />
    <input value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} data-testid={testId} className="w-full border border-slate-300 focus:border-[#0284C7] outline-none rounded-md pl-9 pr-9 py-2.5 text-sm bg-white transition-colors" />
    {value && (
      <button type="button" onClick={() => onChange("")} title="Limpiar búsqueda" data-testid={`${testId}-clear`} className="absolute right-2 top-1/2 -translate-y-1/2 p-1 text-slate-400 hover:text-slate-700 transition-colors">
        <X size={14} />
      </button>
    )}
  </div>
);

export const FilterChips = ({ options, value, onChange, testId }) => (
  <div className="flex gap-2 flex-wrap" data-testid={testId}>
    {options.map((o) => (
      <button key={o.value} type="button" onClick={() => onChange(o.value)} aria-pressed={value === o.value} data-testid={`${testId}-${o.value || "all"}`}
        className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition-colors ${value === o.value ? "bg-[#0F172A] text-white border-[#0F172A]" : "bg-white text-slate-600 border-slate-200 hover:border-[#0284C7] hover:text-[#0284C7]"}`}>
        {o.label}{o.count !== undefined ? ` (${o.count})` : ""}
      </button>
    ))}
  </div>
);

export const EmptyState = ({ icon: Icon, title, hint, testId, children }) => (
  <div className="px-6 py-14 text-center" data-testid={testId}>
    {Icon && <Icon className="mx-auto text-slate-300" size={38} strokeWidth={1.2} />}
    <p className="text-sm font-semibold text-slate-600 mt-4">{title}</p>
    {hint && <p className="text-xs text-slate-400 mt-1.5 max-w-md mx-auto leading-relaxed">{hint}</p>}
    {children && <div className="mt-5">{children}</div>}
  </div>
);

export const LoadingState = ({ testId = "section-loading", text = "Cargando…" }) => (
  <div className="px-6 py-14 flex flex-col items-center gap-3" data-testid={testId}>
    <Loader2 className="animate-spin text-[#0284C7]" size={22} />
    <p className="text-xs text-slate-400">{text}</p>
  </div>
);

export const InfoNote = ({ icon: Icon = Info, title, children, testId, action }) => (
  <div className="bg-sky-50 border border-sky-200 rounded-lg p-4 sm:p-5 flex flex-wrap items-start justify-between gap-4 mb-6" data-testid={testId}>
    <div className="flex items-start gap-3 min-w-0 flex-1">
      <Icon className="text-[#0284C7] shrink-0 mt-0.5" size={20} strokeWidth={1.5} />
      <div className="min-w-0">
        {title && <h3 className="font-heading font-bold text-[#0F172A] text-sm">{title}</h3>}
        <p className="text-xs text-slate-600 leading-relaxed mt-1 max-w-3xl">{children}</p>
      </div>
    </div>
    {action}
  </div>
);

export const Pill = ({ className = "", children, ...rest }) => (
  <span className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-0.5 rounded-full border whitespace-nowrap ${className}`} {...rest}>{children}</span>
);

export const ResultCount = ({ shown, total, noun }) => (
  <p className="text-xs text-slate-400 shrink-0" data-testid="result-count">
    {shown === total ? `${total} ${noun}` : `${shown} de ${total} ${noun}`}
  </p>
);
