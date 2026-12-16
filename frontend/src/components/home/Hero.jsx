import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, Sparkles } from "lucide-react";
import { HeroShowcase } from "@/components/home/HeroShowcase";
import { BTN_MAIN, Glow, WRAP, fadeUp } from "@/components/home/ui";

const TRUST = ["Pago único", "Sin mensualidades", "Modelos de IA de pago", "RUC 20606439327"];

export const Hero = ({ cfg, priceLabel }) => (
  <header className="relative overflow-hidden grain" data-testid="legal-hero">
    <Glow className="w-[720px] h-[720px] -top-64 -left-40 opacity-70" />
    <div className={`${WRAP} relative pt-12 sm:pt-16 lg:pt-20 pb-28 lg:pb-36 grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)] gap-14 lg:gap-12 items-center`}>
      <div>
        <motion.p variants={fadeUp} initial="hidden" animate="visible" custom={0} data-testid="legal-hero-badge"
          className="inline-flex items-center gap-2 rounded-full border border-[#0EA5E9]/40 bg-[#0EA5E9]/10 px-4 py-1.5 text-xs font-semibold text-sky-200">
          <Sparkles size={13} /> Asesoría legal y contable con IA · Perú
        </motion.p>
        <motion.h1 variants={fadeUp} initial="hidden" animate="visible" custom={1} data-testid="legal-hero-title"
          className="mt-6 font-heading font-black text-4xl sm:text-5xl leading-[1.08] tracking-tight text-white">
          Resuelve tu caso real con <span className="text-[#0EA5E9]">IA de pago avanzada</span> y herramientas exactas
        </motion.h1>
        <motion.p variants={fadeUp} initial="hidden" animate="visible" custom={2} className="mt-6 text-base md:text-lg text-slate-300 leading-relaxed max-w-xl">
          Cuéntale tu problema al agente, sube tus papeles y recibe un plan paso a paso, tus escritos listos y cálculos
          exactos bajo la normativa peruana: desalojos, denuncias, alimentos, deudas, temas laborales y SUNAT.
        </motion.p>
        <motion.div variants={fadeUp} initial="hidden" animate="visible" custom={3} className="mt-9 flex flex-col sm:flex-row gap-3">
          <Link to="/acceso" data-testid="legal-hero-cta" className={BTN_MAIN}>
            {cfg.trial_credits > 0 ? `Probar gratis (${cfg.trial_credits} créditos)` : `Abrir mi chat por ${priceLabel}`} <ArrowRight size={18} />
          </Link>
          <a href="#beneficios" data-testid="legal-hero-secondary" className="inline-flex items-center justify-center gap-2 border border-white/15 hover:border-white/40 hover:bg-white/5 text-slate-100 font-semibold px-7 py-3.5 rounded-full text-sm sm:text-base transition-colors">
            Ver qué incluye
          </a>
        </motion.div>
        <motion.ul variants={fadeUp} initial="hidden" animate="visible" custom={4} className="mt-9 flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-400" data-testid="hero-trust-bar">
          {TRUST.map((t) => (
            <li key={t} className="inline-flex items-center gap-1.5"><CheckCircle2 size={14} className="text-[#10B981]" /> {t}</li>
          ))}
        </motion.ul>
      </div>
      <motion.div variants={fadeUp} initial="hidden" animate="visible" custom={2}><HeroShowcase /></motion.div>
    </div>
  </header>
);
