import { useState } from "react";
import { motion } from "framer-motion";
import {
  BookOpenText, BrainCircuit, CalendarClock, Calculator, FileSignature, FileStack, FolderArchive, GitCompareArrows,
  Landmark, Link2, ListChecks, MessageSquareText, RefreshCw, Scale, ShieldCheck, Smartphone, Wallet, Library, Route, Wrench,
} from "lucide-react";
import { CARD_LIGHT, SectionHead, WRAP } from "@/components/home/ui";

const PILLARS = [
  {
    icon: BrainCircuit, tab: "IA de pago avanzada", title: "Modelos de última generación trabajando en tu caso",
    lead: "Mucho más razonamiento que las versiones gratuitas, con memoria de todo lo avanzado.",
    items: [
      [RefreshCw, "Siempre el modelo más reciente", "Actualizamos a los modelos nuevos apenas salen. Tú no pagas más."],
      [Route, "Memoria viva del caso", "Recuerda lo avanzado y te indica el siguiente paso: qué hacer, dónde y en qué orden."],
      [GitCompareArrows, "Cruza todos tus archivos", "PDF, fotos, Excel, audios y videos: los relaciona para hallar pruebas e inconsistencias."],
      [FileSignature, "Redacta tus escritos", "Cartas notariales, denuncias, demandas y contratos en PDF o Word editable."],
    ],
  },
  {
    icon: Wrench, tab: "Herramientas exactas", badge: "0 créditos", title: "Cálculos y verificaciones que no dependen de la IA",
    lead: "Se usan las veces que quieras sin gastar créditos.",
    items: [
      [Calculator, "4 calculadoras por fórmula", "Beneficios sociales, intereses legales, alimentos devengados y alquileres impagos, mes a mes."],
      [ShieldCheck, "Verificar citas", "Busca cada norma citada en fuentes oficiales del Perú, te muestra el enlace y marca las dudosas."],
      [CalendarClock, "Plazos con alertas", "Línea de tiempo con fechas límite y aviso por correo 3 días antes, 1 día antes y el mismo día."],
      [MessageSquareText, "WhatsApp, audios y videos", "Importa tu chat y transcribe audios y videos con minuto y segundo."],
    ],
  },
  {
    icon: FileStack, tab: "Expediente listo", title: "Todo ordenado para presentarlo o llevarlo a tu abogado",
    lead: "Tu caso deja de ser un montón de papeles y capturas sueltas.",
    items: [
      [BookOpenText, "Cuaderno de hechos", "Cada hecho con su fecha y su prueba; se convierte en tu relación de hechos."],
      [Wallet, "Pagos y deudas", "Lo que te deben y cada pago con comprobante. Saldo al día y estado de cuenta."],
      [ListChecks, "Checklist de requisitos", "Qué reunir para tu desalojo, demanda de alimentos, reclamo o cobro."],
      [Library, "Biblioteca PDF", "Los documentos que redacta el agente quedan guardados y descargables."],
      [FileStack, "Expediente foliado en 1 clic", "Un solo PDF con carátula, índice, escrito y anexos numerados."],
    ],
  },
  {
    icon: Landmark, tab: "Respaldo en Perú", title: "Pensado para la normativa y la realidad peruana",
    lead: "Empresa peruana identificable, con Libro de Reclamaciones.",
    items: [
      [Scale, "Civil, penal y contable", "Agente configurado como abogado civil, penal y contador bajo normativa peruana."],
      [FolderArchive, "Descarga completa en ZIP", "Tu caso es tuyo: te llevas todos los archivos y documentos cuando quieras."],
      [Smartphone, "App instalable", "Instálala en tu celular o computadora y retoma tu caso donde lo dejaste."],
      [Link2, "Compártelo con tu abogado", "Enlace de solo lectura, sin que necesite cuenta. Lo anulas cuando quieras."],
    ],
  },
];

export const Pillars = ({ priceLabel }) => {
  const [active, setActive] = useState(0);
  const p = PILLARS[active];
  return (
    <section id="beneficios" className="relative -mt-10 rounded-t-[2rem] sm:rounded-t-[3rem] bg-[#F8FAFC] text-[#0F172A] pt-16 pb-20 lg:pt-20 lg:pb-28 scroll-mt-10 shadow-[0_-24px_60px_-20px_rgba(14,165,233,0.25)]" data-testid="legal-benefits">
      <div className={WRAP}>
        <SectionHead eyebrow="Qué incluye" title="Cuatro pilares, un solo pago">
          {`Todo esto recibes con tu compra de créditos por ${priceLabel}. Elige un pilar para ver el detalle.`}
        </SectionHead>
        <div role="tablist" aria-label="Pilares del servicio" className="mt-10 grid grid-cols-2 lg:grid-cols-4 gap-2 sm:gap-3">
          {PILLARS.map((x, i) => (
            <button key={x.tab} role="tab" aria-selected={i === active} onClick={() => setActive(i)} data-testid={`pillar-tab-${i}`}
              className={`flex items-center gap-2.5 rounded-2xl border px-3 sm:px-4 py-3 text-left text-xs sm:text-sm font-semibold transition-colors ${
                i === active ? "bg-[#020617] border-[#020617] text-white shadow-lg shadow-slate-300/60" : "bg-white border-slate-200/80 text-slate-600 hover:border-[#0284C7] hover:text-[#0F172A]"}`}>
              <x.icon size={18} strokeWidth={1.75} className={`shrink-0 ${i === active ? "text-[#0EA5E9]" : "text-[#0284C7]"}`} />
              <span className="leading-tight">{x.tab}</span>
            </button>
          ))}
        </div>
        <motion.div key={active} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }} role="tabpanel" data-testid="pillar-panel"
          className="mt-4 grid lg:grid-cols-3 gap-3 sm:gap-4">
          <div className="relative overflow-hidden rounded-2xl bg-[#020617] text-white p-6 sm:p-8 lg:row-span-2 flex flex-col justify-between min-h-[220px]">
            <div aria-hidden className="pointer-events-none absolute -top-24 -right-24 w-72 h-72 rounded-full bg-[radial-gradient(closest-side,rgba(14,165,233,0.25),transparent)]" />
            <div className="relative">
              <p.icon size={30} strokeWidth={1.5} className="text-[#0EA5E9]" />
              {p.badge && <span className="ml-3 align-top inline-flex rounded-full bg-[#10B981]/15 border border-[#10B981]/40 text-emerald-300 text-[11px] font-bold px-2.5 py-1" data-testid="pillar-badge">{p.badge}</span>}
              <h3 className="font-heading font-bold text-xl sm:text-2xl mt-5 leading-snug" data-testid="pillar-title">{p.title}</h3>
            </div>
            <p className="relative text-sm text-slate-300 leading-relaxed mt-5">{p.lead}</p>
          </div>
          {p.items.map(([Icon, title, desc], i) => (
            <div key={title} className={`${CARD_LIGHT} p-5 sm:p-6 ${p.items.length === 5 && i === 4 ? "lg:col-span-2" : ""}`} data-testid={`pillar-item-${i}`}>
              <Icon size={22} strokeWidth={1.6} className="text-[#0284C7]" />
              <h4 className="font-heading font-bold text-base mt-3">{title}</h4>
              <p className="text-sm text-slate-600 leading-relaxed mt-1.5">{desc}</p>
            </div>
          ))}
        </motion.div>
      </div>
    </section>
  );
};
