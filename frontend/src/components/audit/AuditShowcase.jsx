import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, CheckCircle2, Download, FileText, ShieldCheck } from "lucide-react";
import { Glow } from "@/components/home/ui";

const SEV = {
  alta: "bg-red-500/15 border-red-500/40 text-red-300",
  media: "bg-amber-500/15 border-amber-500/40 text-amber-300",
  ok: "bg-[#10B981]/15 border-[#10B981]/40 text-emerald-300",
};
const pill = "shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-bold whitespace-nowrap";

const FINDINGS = [
  ["alta", "Retiro en cajero sin sustento", "No hay comprobante ni acuerdo de junta que lo respalde.", "3,000.00"],
  ["alta", "Pago duplicado a proveedor", "El mismo servicio figura pagado dos veces en el mes.", "950.00"],
  ["media", "Factura y cargo no coinciden", "Factura por S/ 2,200.00, cargo bancario por S/ 2,400.00.", "200.00"],
];

const FindingsMock = () => (
  <div>
    <p className="text-[10px] tracking-[0.18em] uppercase font-semibold text-slate-500">Condominio Los Álamos · Enero 2025</p>
    <ul className="mt-3 space-y-2.5" data-testid="audit-mock-findings">
      {FINDINGS.map(([sev, title, desc, amount]) => (
        <li key={title} className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
          <div className="flex items-start gap-2.5">
            <AlertTriangle size={15} className={`shrink-0 mt-0.5 ${sev === "alta" ? "text-red-400" : "text-amber-400"}`} />
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold text-white leading-snug">{title}</p>
              <p className="text-[11px] text-slate-400 leading-snug mt-0.5">{desc}</p>
            </div>
            <span className={`${pill} ${SEV[sev]}`}>Severidad {sev}</span>
          </div>
          <p className="mt-2 text-right font-mono text-xs text-slate-200">S/ {amount}</p>
        </li>
      ))}
    </ul>
    <p className="mt-3 flex items-center justify-between rounded-xl bg-[#0284C7]/15 border border-[#0EA5E9]/30 px-3 py-2.5 text-xs" data-testid="audit-mock-total">
      <span className="font-semibold text-sky-100">Monto observado</span>
      <span className="font-mono font-bold text-white">S/ 4,150.00</span>
    </p>
  </div>
);

const ROWS = [
  ["Vigilancia", "4,500.00", "4,500.00", "ok", "Conforme"],
  ["Mantenimiento", "2,400.00", "2,200.00", "media", "Dif. S/ 200"],
  ["Limpieza (2 cargos)", "1,900.00", "950.00", "alta", "Duplicado"],
  ["Retiro cajero", "3,000.00", "—", "alta", "Sin sustento"],
];

const ReconcileMock = () => (
  <div>
    <p className="text-[10px] tracking-[0.18em] uppercase font-semibold text-slate-500">Banco frente a comprobantes</p>
    <div className="mt-3 rounded-xl border border-white/10 bg-white/[0.03] overflow-hidden" data-testid="audit-mock-reconcile">
      <table className="w-full text-[11px]">
        <thead>
          <tr className="text-left text-slate-500 border-b border-white/10">
            <th className="font-semibold px-3 py-2">Egreso</th>
            <th className="font-semibold px-2 py-2 text-right">Banco</th>
            <th className="font-semibold px-2 py-2 text-right hidden sm:table-cell">Factura</th>
            <th className="font-semibold px-3 py-2 text-right">Estado</th>
          </tr>
        </thead>
        <tbody>
          {ROWS.map(([name, bank, doc, sev, label]) => (
            <tr key={name} className="border-b border-white/5 last:border-b-0">
              <td className="px-3 py-2.5 text-slate-200">{name}</td>
              <td className="px-2 py-2.5 text-right font-mono text-slate-300">{bank}</td>
              <td className="px-2 py-2.5 text-right font-mono text-slate-300 hidden sm:table-cell">{doc}</td>
              <td className="px-3 py-2.5 text-right"><span className={`${pill} ${SEV[sev]}`}>{label}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
    <p className="mt-3 text-[11px] text-slate-400 leading-relaxed">Cada egreso del estado de cuenta se cruza con su factura o recibo. Lo que no cuadra pasa al informe como hallazgo.</p>
  </div>
);

const SECTIONS = ["Resumen ejecutivo", "Alcance y objetivos", "Documentos revisados", "Análisis financiero detallado", "Hallazgos y observaciones", "Posibles irregularidades", "Recomendaciones", "Conclusión y opinión del auditor"];

const ReportMock = () => (
  <div>
    <div className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/[0.03] p-3">
      <span className="shrink-0 inline-flex w-9 h-9 items-center justify-center rounded-lg bg-[#0EA5E9]/10 text-[#0EA5E9]"><FileText size={17} /></span>
      <span className="min-w-0 flex-1">
        <span className="block text-xs font-semibold text-white">Informe de auditoría</span>
        <span className="block text-[11px] text-slate-400 mt-0.5">8 secciones · con código de verificación</span>
      </span>
      <span className="shrink-0 inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 text-[11px] font-semibold text-slate-200"><Download size={12} className="text-[#0EA5E9]" /> PDF</span>
    </div>
    <ol className="mt-3 grid sm:grid-cols-2 gap-x-4 gap-y-2" data-testid="audit-mock-sections">
      {SECTIONS.map((s, i) => (
        <li key={s} className="flex items-center gap-2 text-[11px] text-slate-300">
          <span className="shrink-0 inline-flex w-5 h-5 items-center justify-center rounded-full bg-white/5 font-mono text-[10px] text-sky-300">{i + 1}</span>{s}
        </li>
      ))}
    </ol>
    <p className="mt-4 flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.03] px-3 py-2.5 text-[11px] text-slate-300">
      <ShieldCheck size={15} className="text-[#0EA5E9] shrink-0" /> Elaborado conforme a la Ley N° 27157 y su Reglamento.
    </p>
  </div>
);

const SHOTS = [
  { key: "hallazgos", label: "Hallazgos", View: FindingsMock, caption: "Cada hallazgo con su severidad y su monto" },
  { key: "conciliacion", label: "Conciliación", View: ReconcileMock, caption: "Los movimientos del banco, cruzados uno a uno" },
  { key: "informe", label: "Informe PDF", View: ReportMock, caption: "Un informe ordenado para presentar a la junta" },
];

export const AuditShowcase = () => {
  const [active, setActive] = useState(0);
  const { key, View, caption } = SHOTS[active];
  return (
    <div className="relative" data-testid="audit-showcase">
      <Glow className="-inset-10 sm:-inset-16" />
      <div className="relative rounded-2xl border border-white/10 bg-[#0B1220] shadow-2xl shadow-black/50 overflow-hidden">
        <div className="flex items-center gap-3 px-2 sm:px-4 py-2.5 border-b border-white/10">
          <div className="hidden sm:flex items-center gap-1.5 shrink-0">
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
          </div>
          <div role="tablist" aria-label="Vistas de la auditoría" className="flex gap-1 overflow-x-auto min-w-0">
            {SHOTS.map((s, i) => (
              <button key={s.key} role="tab" aria-selected={i === active} onClick={() => setActive(i)} data-testid={`audit-shot-tab-${s.key}`}
                className={`px-2.5 sm:px-3 py-1.5 rounded-full text-[11px] sm:text-xs font-semibold whitespace-nowrap transition-colors ${i === active ? "bg-[#0284C7] text-white" : "text-slate-400 hover:text-white hover:bg-white/5"}`}>
                {s.label}
              </button>
            ))}
          </div>
        </div>
        <div className="p-3 sm:p-5 min-h-[360px]">
          <AnimatePresence mode="wait">
            <motion.div key={key} role="tabpanel" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.2 }} data-testid={`audit-preview-${key}`}>
              <View />
            </motion.div>
          </AnimatePresence>
        </div>
        <p className="px-4 py-3 text-xs text-slate-400 flex items-start gap-2 border-t border-white/10" data-testid="audit-shot-caption">
          <CheckCircle2 size={14} className="text-[#10B981] shrink-0 mt-0.5" />
          <span>{caption}. <span className="text-slate-500">Ejemplo con datos ficticios.</span></span>
        </p>
      </div>
    </div>
  );
};
