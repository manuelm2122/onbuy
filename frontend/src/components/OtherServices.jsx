import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, ChevronDown, LayoutGrid } from "lucide-react";
import { SERVICES } from "@/constants/services";

const ServiceItem = ({ s, prefix, onClick, className, children }) =>
  s.external ? (
    <a href={s.href} target="_blank" rel="noopener noreferrer" onClick={onClick} className={className} data-testid={`${prefix}-${s.key}`}>{children}</a>
  ) : (
    <Link to={s.href} onClick={() => { window.scrollTo(0, 0); onClick?.(); }} className={className} data-testid={`${prefix}-${s.key}`}>{children}</Link>
  );

const others = (exclude) => SERVICES.filter((s) => s.key !== exclude);

export const ServiceRows = ({ exclude = "legal", prefix, onClick }) =>
  others(exclude).map((s) => (
    <ServiceItem key={s.key} s={s} prefix={prefix} onClick={onClick}
      className="group flex items-start gap-3 rounded-xl p-3 hover:bg-white/[0.06] transition-colors">
      <span className="shrink-0 inline-flex w-9 h-9 items-center justify-center rounded-lg bg-[#0EA5E9]/10 text-[#0EA5E9]"><s.icon size={18} strokeWidth={1.75} /></span>
      <span className="min-w-0 flex-1">
        <span className="flex items-center gap-1.5 text-sm font-semibold text-white">{s.name}{s.external && <ArrowUpRight size={13} className="text-slate-500 group-hover:text-[#0EA5E9] transition-colors" />}</span>
        <span className="block text-xs text-slate-400 leading-snug mt-0.5">{s.blurb}</span>
      </span>
    </ServiceItem>
  ));

export const OtherServicesMenu = ({ exclude = "legal", className = "", compact = false }) => {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const outside = (e) => !ref.current?.contains(e.target) && setOpen(false);
    const esc = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", outside);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", outside); document.removeEventListener("keydown", esc); };
  }, [open]);

  return (
    <div ref={ref} className={`sm:relative ${className}`}>
      <button type="button" onClick={() => setOpen(!open)} aria-haspopup="menu" aria-expanded={open} aria-label="Otros servicios" data-testid="other-services-btn"
        className="inline-flex items-center gap-2 rounded-full border border-[#0EA5E9]/60 bg-[#0EA5E9]/10 hover:bg-[#0EA5E9]/20 text-sky-100 text-sm font-semibold px-3.5 py-2 shadow-[0_0_18px_rgba(14,165,233,0.28)] hover:shadow-[0_0_24px_rgba(14,165,233,0.45)] transition-[background-color,box-shadow] whitespace-nowrap">
        <LayoutGrid size={15} className="text-[#0EA5E9]" />
        <span className={compact ? "hidden sm:inline" : ""}>Otros Servicios</span>
        <ChevronDown size={14} className={`transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <div role="menu" data-testid="other-services-menu"
          className="absolute z-50 top-full mt-2 inset-x-3 sm:inset-x-auto sm:right-0 sm:w-[22rem] rounded-2xl border border-white/10 bg-[#0B1220] p-2 shadow-2xl shadow-black/60">
          <p className="px-3 pt-2 pb-1 text-[10px] tracking-[0.2em] uppercase font-semibold text-slate-500">Ecosistema OnBuySolutions</p>
          <ServiceRows exclude={exclude} prefix="other-service" onClick={() => setOpen(false)} />
        </div>
      )}
    </div>
  );
};

export const OtherServicesCard = ({ exclude = "legal", onClick }) => (
  <div className="rounded-2xl border border-[#0EA5E9]/40 bg-[#0EA5E9]/[0.06] p-2 shadow-[0_0_18px_rgba(14,165,233,0.15)]" data-testid="other-services-card">
    <p className="flex items-center gap-2 px-3 pt-2 pb-1 text-sm font-semibold text-sky-100"><LayoutGrid size={15} className="text-[#0EA5E9]" /> Otros Servicios</p>
    <ServiceRows exclude={exclude} prefix="mobile-other-service" onClick={onClick} />
  </div>
);

export const Ecosystem = () => (
  <section id="otros-servicios" className="bg-[#F8FAFC] text-[#0F172A] py-16 lg:py-20 scroll-mt-16" data-testid="home-ecosystem">
    <div className="max-w-7xl mx-auto px-5 sm:px-6 lg:px-10">
      <p className="text-xs tracking-[0.25em] uppercase font-semibold text-[#0284C7] mb-3">Ecosistema OnBuySolutions</p>
      <h2 className="font-heading font-black text-xl sm:text-2xl tracking-tight">Otros servicios digitales</h2>
      <div className="mt-8 grid sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        {others("legal").map((s) => (
          <ServiceItem key={s.key} s={s} prefix="ecosystem-card"
            className="group rounded-2xl border border-slate-200/80 bg-white shadow-sm shadow-slate-200/50 p-5 hover:border-[#0284C7] hover:shadow-md transition-[border-color,box-shadow]">
            <span className="flex items-center justify-between">
              <span className="inline-flex w-10 h-10 items-center justify-center rounded-xl bg-sky-50 text-[#0284C7]"><s.icon size={20} strokeWidth={1.75} /></span>
              <ArrowUpRight size={16} className="text-slate-300 group-hover:text-[#0284C7] transition-colors" />
            </span>
            <span className="block font-heading font-bold text-base mt-4">{s.name}</span>
            <span className="block text-sm text-slate-600 leading-snug mt-1">{s.blurb}</span>
          </ServiceItem>
        ))}
      </div>
    </div>
  </section>
);
