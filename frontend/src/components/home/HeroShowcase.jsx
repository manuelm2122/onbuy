import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  BadgeCheck, BookOpenText, Calculator, CheckCircle2, Download, FileStack, FileText, MapPin, MessageSquareText, Mic,
  Paperclip, Scale, ShieldAlert, ShieldCheck,
} from "lucide-react";
import { CARD_DARK, Glow } from "@/components/home/ui";

const chip = "inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 text-[11px] font-semibold text-slate-200";
const free = "shrink-0 rounded-full bg-[#10B981]/15 border border-[#10B981]/40 text-emerald-300 text-[10px] font-bold px-2 py-0.5";

const ROUTE = [["Emplazamiento", "done"], ["Conciliación", "here"], ["Demanda", "todo"]];

const ChatMock = () => (
  <div className="space-y-3">
    <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3" data-testid="mock-case-route">
      <p className="text-[10px] tracking-[0.18em] uppercase font-semibold text-slate-500">Ruta del caso · Conflicto laboral</p>
      <ol className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px] font-semibold">
        {ROUTE.map(([name, state], i) => (
          <li key={name} className="flex items-center gap-1.5">
            {i > 0 && <span className="hidden sm:block w-5 h-px bg-white/15 shrink-0" />}
            <span className={`inline-flex items-center gap-1 rounded-full px-2 py-1 whitespace-nowrap ${
              state === "here" ? "bg-[#0284C7] text-white" : state === "done" ? "bg-[#10B981]/15 text-emerald-300" : "bg-white/5 text-slate-500"}`}>
              {state === "done" && <CheckCircle2 size={11} />}
              {state === "here" && <MapPin size={11} />}
              {state === "here" ? `${name} · estás aquí` : name}
            </span>
          </li>
        ))}
      </ol>
    </div>
    <div className="ml-auto max-w-[88%] rounded-2xl rounded-br-md bg-[#0284C7] text-white px-3.5 py-2.5 text-xs leading-relaxed" data-testid="mock-client-message">
      Hace tres meses no me pagan el sueldo y ahora me dicen que ya no vaya. Adjunto mis boletas.
      <span className="mt-2 flex w-fit items-center gap-1.5 rounded-lg bg-white/15 px-2 py-1 text-[11px] font-semibold"><Paperclip size={11} /> boletas-de-pago.pdf</span>
    </div>
    <div className="max-w-[92%] rounded-2xl rounded-bl-md border border-white/10 bg-white/[0.04] px-3.5 py-2.5 text-xs leading-relaxed text-slate-200" data-testid="mock-agent-message">
      <p className="flex items-center gap-1.5 text-[11px] font-semibold text-sky-300 mb-1.5"><Scale size={12} /> Agente legal · Perú</p>
      La falta de pago de tu remuneración es un acto de hostilidad equiparable al despido. El primer paso es emplazar por
      escrito a tu empleador: ya dejé lista la carta notarial.
      <span className="mt-2.5 flex w-fit items-center gap-1.5 rounded-full bg-[#10B981]/15 border border-[#10B981]/40 px-2.5 py-1 text-[11px] font-semibold text-emerald-300" data-testid="mock-verified-badge">
        <BadgeCheck size={13} className="shrink-0" /> Cita verificada · Art. 30 D.S. 003-97-TR
      </span>
    </div>
    <div className="flex flex-wrap gap-1.5" data-testid="mock-chat-actions">
      <span className={chip}><Download size={12} className="text-[#0EA5E9]" /> Descargar PDF</span>
      <span className={chip}><FileText size={12} className="text-[#0EA5E9]" /> Word editable</span>
      <span className={chip}><ShieldCheck size={12} className="text-[#10B981]" /> Verificar citas</span>
    </div>
  </div>
);

const DOCS = [
  [FileText, "Carta notarial de emplazamiento", "Redactada con los datos de tu expediente", ["PDF", "DOCX"]],
  [Calculator, "Liquidación de beneficios sociales", "Cálculo por fórmula, con detalle mes a mes", ["PDF"]],
  [FileStack, "Expediente foliado listo para presentar", "Carátula, índice, escrito y anexos numerados", ["PDF"]],
];

const LibraryMock = () => (
  <div>
    <p className="text-[10px] tracking-[0.18em] uppercase font-semibold text-slate-500">Biblioteca del caso · 3 documentos</p>
    <ul className="mt-3 space-y-2.5" data-testid="mock-library-list">
      {DOCS.map(([Icon, name, meta, formats]) => (
        <li key={name} className="flex items-center gap-3 rounded-xl border border-white/10 bg-white/[0.03] p-3">
          <span className="shrink-0 inline-flex w-9 h-9 items-center justify-center rounded-lg bg-[#0EA5E9]/10 text-[#0EA5E9]"><Icon size={17} strokeWidth={1.75} /></span>
          <span className="min-w-0 flex-1">
            <span className="block text-xs font-semibold text-white leading-snug">{name}</span>
            <span className="block text-[11px] text-slate-400 leading-snug mt-0.5">{meta}</span>
          </span>
          <span className="shrink-0 flex flex-col sm:flex-row gap-1">
            {formats.map((f) => (
              <span key={f} className="rounded-md border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] font-bold text-slate-200 text-center">.{f.toLowerCase()}</span>
            ))}
          </span>
        </li>
      ))}
    </ul>
  </div>
);

const FACTS = [
  [MessageSquareText, "12 ene", "Chat de WhatsApp importado", "«Este mes no habrá pago, ten paciencia»"],
  [Mic, "03 mar", "Audio transcrito · 01:24", "«Desde mañana ya no vengas»"],
];
const CALC = [["CTS trunca", "1,250.00"], ["Vacaciones truncas", "833.33"], ["Gratificación trunca", "500.00"]];

const EvidenceMock = () => (
  <div className="space-y-3">
    <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3" data-testid="mock-facts">
      <p className="flex items-center gap-1.5 text-[11px] font-semibold text-sky-300"><BookOpenText size={13} /> Cuaderno de hechos</p>
      <ul className="mt-2 space-y-2">
        {FACTS.map(([Icon, date, title, quote]) => (
          <li key={title} className="flex items-start gap-2.5">
            <span className="shrink-0 inline-flex w-7 h-7 items-center justify-center rounded-lg bg-white/5 text-slate-300"><Icon size={14} /></span>
            <span className="min-w-0 flex-1 text-[11px] leading-snug">
              <span className="block font-semibold text-white">{date} · {title}</span>
              <span className="block text-slate-400 mt-0.5">{quote}</span>
            </span>
            <span className={free}>0 créditos</span>
          </li>
        ))}
      </ul>
    </div>
    <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3" data-testid="mock-calculator">
      <p className="flex items-center justify-between gap-2 text-[11px] font-semibold text-sky-300">
        <span className="flex items-center gap-1.5"><Calculator size={13} /> Calculadora exacta · Beneficios sociales</span>
        <span className={free}>0 créditos</span>
      </p>
      <table className="mt-2 w-full text-[11px]">
        <tbody>
          {CALC.map(([label, value]) => (
            <tr key={label} className="border-b border-white/5">
              <td className="py-1.5 text-slate-300">{label}</td>
              <td className="py-1.5 text-right font-mono text-slate-200">S/ {value}</td>
            </tr>
          ))}
          <tr>
            <td className="pt-2 font-semibold text-white">Total a reclamar</td>
            <td className="pt-2 text-right font-mono font-bold text-emerald-300">S/ 2,583.33</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
);

const SHOTS = [
  { key: "chat", label: "Chat del caso", View: ChatMock, caption: "El agente te indica el siguiente paso y verifica cada cita legal" },
  { key: "biblioteca", label: "Biblioteca", View: LibraryMock, caption: "Cada documento redactado queda guardado y listo para descargar" },
  { key: "imagen", label: "Evidencia visual", View: EvidenceMock, caption: "Hechos con su prueba y cálculos exactos, sin gastar créditos" },
];

const AREAS = [
  { icon: Scale, name: "Civil", items: "Desalojos, deudas, familia" },
  { icon: ShieldAlert, name: "Penal", items: "Denuncias con hechos y pruebas" },
  { icon: Calculator, name: "Contable", items: "SUNAT y liquidaciones" },
];

export const HeroShowcase = () => {
  const [active, setActive] = useState(0);
  const { key, View, caption } = SHOTS[active];
  return (
    <div className="relative" data-testid="hero-showcase">
      <Glow className="-inset-10 sm:-inset-16" />
      <div className="relative rounded-2xl border border-white/10 bg-[#0B1220] shadow-2xl shadow-black/50 overflow-hidden">
        <div className="flex items-center gap-3 px-2 sm:px-4 py-2.5 border-b border-white/10">
          <div className="hidden sm:flex items-center gap-1.5 shrink-0">
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
          </div>
          <div role="tablist" aria-label="Vistas del sistema" className="flex gap-1 overflow-x-auto min-w-0">
            {SHOTS.map((s, i) => (
              <button key={s.key} role="tab" aria-selected={i === active} onClick={() => setActive(i)} data-testid={`hero-shot-tab-${s.key}`}
                className={`px-2.5 sm:px-3 py-1.5 rounded-full text-[11px] sm:text-xs font-semibold whitespace-nowrap transition-colors ${i === active ? "bg-[#0284C7] text-white" : "text-slate-400 hover:text-white hover:bg-white/5"}`}>
                {s.label}
              </button>
            ))}
          </div>
        </div>
        <div className="p-3 sm:p-5 min-h-[372px]">
          <AnimatePresence mode="wait">
            <motion.div key={key} role="tabpanel" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.2 }} data-testid={`legal-preview-${active}`}>
              <View />
            </motion.div>
          </AnimatePresence>
        </div>
        <p className="px-4 py-3 text-xs text-slate-400 flex items-start gap-2 border-t border-white/10" data-testid="hero-shot-caption">
          <CheckCircle2 size={14} className="text-[#10B981] shrink-0 mt-0.5" />
          <span>{caption}. <span className="text-slate-500">Caso de ejemplo ilustrativo.</span></span>
        </p>
      </div>
      <div className="relative mt-3 grid grid-cols-3 gap-2 sm:gap-3" data-testid="hero-areas">
        {AREAS.map((a) => (
          <div key={a.name} className={`${CARD_DARK} p-3 sm:p-4 backdrop-blur`} data-testid={`hero-area-${a.name.toLowerCase()}`}>
            <a.icon size={18} strokeWidth={1.75} className="text-[#0EA5E9]" />
            <p className="font-heading font-bold text-sm text-white mt-2">{a.name}</p>
            <p className="text-[11px] leading-snug text-slate-400 mt-1">{a.items}</p>
          </div>
        ))}
      </div>
    </div>
  );
};
