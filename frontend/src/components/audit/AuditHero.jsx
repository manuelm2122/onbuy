import { motion } from "framer-motion";
import { ArrowRight, Building2, CheckCircle2 } from "lucide-react";
import { AuditShowcase } from "@/components/audit/AuditShowcase";
import { BTN_MAIN, Glow, WRAP, fadeUp } from "@/components/home/ui";

const TRUST = ["Evaluación inicial sin compromiso", "Informe en PDF", "Normativa peruana", "RUC 20606439327"];
const show = (i) => ({ variants: fadeUp, initial: "hidden", animate: "visible", custom: i });

export const AuditHero = () => (
  <header id="inicio" className="relative overflow-hidden grain pt-16" data-testid="audit-hero">
    <Glow className="w-[720px] h-[720px] -top-64 -left-40 opacity-70" />
    <div className={`${WRAP} relative pt-12 sm:pt-16 lg:pt-20 pb-28 lg:pb-36 grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)] gap-14 lg:gap-12 items-center`}>
      <div>
        <motion.p {...show(0)} data-testid="audit-hero-badge"
          className="inline-flex items-center gap-2 rounded-full border border-[#0EA5E9]/40 bg-[#0EA5E9]/10 px-4 py-1.5 text-xs font-semibold text-sky-200">
          <Building2 size={13} /> Auditoría inteligente de condominios · Perú
        </motion.p>
        <motion.h1 {...show(1)} data-testid="hero-title"
          className="mt-6 font-heading font-black text-4xl sm:text-5xl leading-[1.08] tracking-tight text-white">
          Las cuentas de tu condominio, auditadas por <span className="text-[#0EA5E9]">Inteligencia Artificial</span>
        </motion.h1>
        <motion.p {...show(2)} className="mt-6 text-base md:text-lg text-slate-300 leading-relaxed max-w-xl">
          Sube facturas, estados de cuenta y recibos. Nuestra IA — Google Gemini, la más avanzada del mundo — realiza la
          auditoría completa y genera un informe profesional con valor legal en minutos, no en semanas.
        </motion.p>
        <motion.div {...show(3)} className="mt-9 flex flex-col sm:flex-row gap-3">
          <a href="#contacto" data-testid="hero-cta-btn" className={BTN_MAIN}>Solicitar cotización <ArrowRight size={18} /></a>
          <a href="#como-funciona" data-testid="hero-secondary-btn"
            className="inline-flex items-center justify-center gap-2 border border-white/15 hover:border-white/40 hover:bg-white/5 text-slate-100 font-semibold px-7 py-3.5 rounded-full text-sm sm:text-base transition-colors">
            Ver cómo funciona
          </a>
        </motion.div>
        <motion.ul {...show(4)} className="mt-9 flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-400" data-testid="audit-trust-bar">
          {TRUST.map((t) => (
            <li key={t} className="inline-flex items-center gap-1.5"><CheckCircle2 size={14} className="text-[#10B981]" /> {t}</li>
          ))}
        </motion.ul>
      </div>
      <motion.div {...show(2)}><AuditShowcase /></motion.div>
    </div>
  </header>
);
