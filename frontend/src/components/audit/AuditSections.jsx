import { motion } from "framer-motion";
import {
  ArrowRight, BrainCircuit, Building2, CheckCircle2, FileBadge, FileCheck2, FileSearch, Landmark, ScanLine, ShieldCheck, Upload,
} from "lucide-react";
import { BTN_MAIN, CARD_DARK, CARD_LIGHT, Glow, SectionHead, WRAP, inView } from "@/components/home/ui";

const LIMA_IMG =
  "https://images.unsplash.com/photo-1531968455001-5c5272a41129?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NTYxODF8MHwxfHNlYXJjaHwyfHxsaW1hJTIwcGVydSUyMGNpdHl8ZW58MHx8fHwxNzgzNjI5Njg2fDA&ixlib=rb-4.1.0&q=85";

const STEPS = [
  [Upload, "Cuéntanos tu caso y envía tus documentos", "Un asesor te contacta, te cotiza y recibe tus facturas, estados de cuenta, recibos, actas y presupuestos (PDF, imágenes, Excel o CSV)."],
  [BrainCircuit, "Nuestro equipo audita con IA", "Google Gemini, la IA más avanzada, cruza cada documento: concilia cuentas, detecta duplicados, pagos sin sustento e irregularidades."],
  [FileBadge, "Recibe tu informe legal", "Informe profesional en PDF con hallazgos, severidades, recomendaciones y opinión del auditor, listo para el fin que decidas."],
];

export const AuditSteps = () => (
  <section id="como-funciona" className="relative -mt-10 rounded-t-[2rem] sm:rounded-t-[3rem] bg-[#F8FAFC] text-[#0F172A] pt-16 pb-20 lg:pt-20 lg:pb-28 scroll-mt-10 shadow-[0_-24px_60px_-20px_rgba(14,165,233,0.25)]" data-testid="audit-steps">
    <div className={WRAP}>
      <SectionHead eyebrow="Proceso" title="Tres pasos. Cero complicaciones." />
      <div className="mt-12 grid md:grid-cols-3 gap-3 sm:gap-4">
        {STEPS.map(([Icon, title, desc], i) => (
          <motion.div key={title} {...inView} custom={i} data-testid={`step-card-${i + 1}`}
            className={`${CARD_LIGHT} relative overflow-hidden p-6 sm:p-8 hover:border-[#0284C7] hover:shadow-md transition-[border-color,box-shadow]`}>
            <span aria-hidden className="font-heading font-black text-6xl text-slate-100 absolute top-4 right-6">0{i + 1}</span>
            <span className="relative inline-flex w-12 h-12 items-center justify-center rounded-2xl bg-sky-50 text-[#0284C7]"><Icon size={24} strokeWidth={1.6} /></span>
            <h3 className="relative font-heading font-bold text-lg mt-6">{title}</h3>
            <p className="relative text-slate-600 text-sm leading-relaxed mt-2">{desc}</p>
          </motion.div>
        ))}
      </div>
    </div>
  </section>
);

const FEATURES = [
  [FileSearch, "Detección de irregularidades", "Identifica pagos duplicados, montos inconsistentes, retiros inusuales y gastos sin sustento documentario.", "lg:col-span-2"],
  [Landmark, "Conciliación bancaria", "Cruza estados de cuenta con facturas y recibos para verificar que cada egreso tenga respaldo real.", ""],
  [ShieldCheck, "Marco legal peruano", "Análisis conforme a la Ley N° 27157, su Reglamento (D.S. N° 035-2006-VIVIENDA) y las Normas Internacionales de Auditoría.", ""],
  [FileCheck2, "Informe con valor legal", "PDF profesional con código de verificación, apto para juntas de propietarios, administraciones o procedimientos legales.", ""],
  [ScanLine, "Lectura de cualquier formato", "Facturas escaneadas, fotos de recibos, PDFs bancarios o planillas Excel: la IA lee y entiende todo.", ""],
  [Building2, "Hecho para condominios", "Diseñado para juntas de propietarios, administradores y residentes que exigen transparencia en las cuentas.", "lg:col-span-3"],
];

export const AuditFeatures = () => (
  <section id="servicios" className="relative overflow-hidden bg-[#020617] py-20 lg:py-28 grain scroll-mt-16" data-testid="audit-features">
    <Glow className="w-[640px] h-[640px] -bottom-72 -right-40 opacity-60" />
    <div className={`${WRAP} relative`}>
      <SectionHead dark eyebrow="Servicios" title="Todo lo que un auditor haría, más rápido y sin sesgos" />
      <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4">
        {FEATURES.map(([Icon, title, desc, span], i) => (
          <motion.div key={title} {...inView} custom={i % 3} data-testid={`feature-card-${i + 1}`}
            className={`${CARD_DARK} ${span} p-6 sm:p-8 hover:border-[#0EA5E9]/50 hover:bg-white/[0.05] transition-[border-color,background-color]`}>
            <span className="inline-flex w-11 h-11 items-center justify-center rounded-xl bg-[#0EA5E9]/10 text-[#0EA5E9]"><Icon size={22} strokeWidth={1.6} /></span>
            <h3 className="font-heading font-bold text-lg text-white mt-5">{title}</h3>
            <p className="text-slate-400 text-sm leading-relaxed mt-2 max-w-2xl">{desc}</p>
          </motion.div>
        ))}
      </div>
    </div>
  </section>
);

const NORMS = [
  "Ley N° 27157 — Regularización de Edificaciones, Propiedad Exclusiva y Común",
  "D.S. N° 035-2006-VIVIENDA — TUO del Reglamento de la Ley N° 27157",
  "Normas Internacionales de Auditoría (NIA)",
  "Código Civil peruano y buenas prácticas contables",
];

export const AuditLegal = () => (
  <section className="bg-[#F8FAFC] text-[#0F172A] py-20 lg:py-28" data-testid="audit-legal">
    <div className={`${WRAP} grid lg:grid-cols-12 gap-8 lg:gap-12 items-center`}>
      <div className="lg:col-span-5 relative">
        <img src={LIMA_IMG} alt="Lima, Perú" loading="lazy" className="w-full h-64 sm:h-80 lg:h-[420px] object-cover rounded-3xl shadow-xl shadow-slate-300/60" />
      </div>
      <div className="lg:col-span-7">
        <SectionHead eyebrow="Especialistas en Perú" title="Auditoría conforme a la normativa peruana">
          Cada informe se elabora aplicando el marco legal que rige a los condominios y juntas de propietarios en el Perú, para que tenga sustento real ante cualquier instancia.
        </SectionHead>
        <ul className="mt-8 grid sm:grid-cols-2 gap-3">
          {NORMS.map((item, i) => (
            <li key={item} className={`${CARD_LIGHT} flex items-start gap-3 p-4 text-sm text-slate-700 leading-relaxed`} data-testid={`audit-norm-${i}`}>
              <CheckCircle2 className="text-[#0284C7] shrink-0 mt-0.5" size={18} /> {item}
            </li>
          ))}
        </ul>
      </div>
    </div>
  </section>
);

const QUOTE = [
  "Evaluación inicial de tu caso sin compromiso",
  "Cotización según número de departamentos y años a auditar",
  "Recolección y revisión de documentos con tu asesor",
  "Informe de auditoría en PDF con hallazgos y sustento",
  "Asesoramiento legal sobre los pasos a seguir",
];

export const AuditQuote = () => (
  <section id="precios" className="relative overflow-hidden bg-[#020617] py-20 lg:py-28 grain scroll-mt-16" data-testid="audit-quote-section">
    <Glow className="w-[640px] h-[640px] -top-72 -left-40 opacity-60" />
    <div className={`${WRAP} relative grid lg:grid-cols-2 gap-10 lg:gap-12 items-center`}>
      <div>
        <SectionHead dark eyebrow="Cómo contratar" title="Un asesor te acompaña en todo el proceso">
          Cada condominio es distinto y la mayoría de casos requiere asesoramiento legal. Por eso no vendemos la auditoría como
          autoservicio: nos cuentas tu situación, te cotizamos según el tamaño del condominio y los años a revisar, y nuestro
          equipo gestiona la auditoría de principio a fin.
        </SectionHead>
        <a href="#contacto" data-testid="audit-quote-cta" className={`${BTN_MAIN} mt-8`}>Solicitar cotización <ArrowRight size={16} /></a>
        <p className="mt-4 text-xs text-slate-500">También puedes escribirnos por WhatsApp con el botón verde.</p>
      </div>
      <ul className="space-y-3">
        {QUOTE.map((t, i) => (
          <motion.li key={t} {...inView} custom={i} data-testid={`audit-quote-item-${i}`}
            className={`${CARD_DARK} flex items-center gap-4 p-4 sm:p-5 text-sm text-slate-200`}>
            <span className="shrink-0 inline-flex w-8 h-8 items-center justify-center rounded-full bg-[#0EA5E9]/10 text-[#0EA5E9] font-heading font-bold text-xs">{i + 1}</span>
            {t}
          </motion.li>
        ))}
      </ul>
    </div>
    <div className={`${WRAP} relative mt-16 lg:mt-20`}>
      <div className="relative overflow-hidden rounded-3xl bg-[#0284C7] px-6 py-10 sm:px-10 sm:py-12 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-8 shadow-[0_0_60px_-10px_rgba(14,165,233,0.55)]" data-testid="audit-cta-banner">
        <div aria-hidden className="pointer-events-none absolute -top-32 -right-24 w-96 h-96 rounded-full bg-[radial-gradient(closest-side,rgba(255,255,255,0.22),transparent)]" />
        <div className="relative">
          <h2 className="font-heading font-black text-2xl sm:text-3xl lg:text-4xl tracking-tight text-white max-w-xl">¿Sospechas de las cuentas de tu condominio?</h2>
          <p className="text-sky-100 mt-3 max-w-xl text-sm md:text-base">Obtén claridad hoy mismo con una auditoría completa impulsada por IA.</p>
        </div>
        <a href="#contacto" data-testid="cta-banner-btn"
          className="relative inline-flex items-center gap-2 bg-[#020617] hover:bg-slate-900 text-white font-semibold px-7 py-3.5 rounded-full transition-colors shrink-0">
          Hablar con un asesor <ArrowRight size={18} />
        </a>
      </div>
    </div>
  </section>
);
