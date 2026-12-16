import { useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Calculator, CheckCircle2, Scale, ShieldAlert, Sparkles } from "lucide-react";
import { BTN_MAIN, CARD_DARK, Glow, WRAP, fadeUp } from "@/components/home/ui";

const SHOTS = [
  { key: "chat", label: "Chat del caso", src: "/previews/consultoria-chat.jpg", caption: "Expediente del caso con análisis y documentos al instante" },
  { key: "biblioteca", label: "Biblioteca", src: "/previews/consultoria-biblioteca.jpg", caption: "Cada documento redactado queda guardado y se descarga en PDF" },
  { key: "imagen", label: "Evidencia visual", src: "/previews/consultoria-imagen.jpg", caption: "Diagramas y evidencia visual para explicar tu caso" },
];

const AREAS = [
  { icon: Scale, name: "Civil", items: "Desalojos, deudas, familia" },
  { icon: ShieldAlert, name: "Penal", items: "Denuncias con hechos y pruebas" },
  { icon: Calculator, name: "Contable", items: "SUNAT y liquidaciones" },
];

const TRUST = ["Pago único", "Sin mensualidades", "Modelos de IA de pago", "RUC 20606439327"];

const Showcase = () => {
  const [active, setActive] = useState(0);
  const shot = SHOTS[active];
  return (
    <div className="relative" data-testid="hero-showcase">
      <Glow className="-inset-10 sm:-inset-16" />
      <div className="relative rounded-2xl border border-white/10 bg-[#0B1220] shadow-2xl shadow-black/50 overflow-hidden">
        <div className="flex items-center gap-3 px-3 sm:px-4 py-2.5 border-b border-white/10">
          <div className="hidden sm:flex items-center gap-1.5 shrink-0">
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
            <span className="w-2.5 h-2.5 rounded-full bg-slate-600" />
          </div>
          <div role="tablist" aria-label="Capturas del sistema" className="flex gap-1 overflow-x-auto">
            {SHOTS.map((s, i) => (
              <button key={s.key} role="tab" aria-selected={i === active} onClick={() => setActive(i)} data-testid={`hero-shot-tab-${s.key}`}
                className={`px-3 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition-colors ${i === active ? "bg-[#0284C7] text-white" : "text-slate-400 hover:text-white hover:bg-white/5"}`}>
                {s.label}
              </button>
            ))}
          </div>
        </div>
        <div className="relative aspect-[2160/1193] bg-slate-900">
          <AnimatePresence mode="wait">
            <motion.img key={shot.key} src={shot.src} alt={shot.caption} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.25 }}
              className="absolute inset-0 w-full h-full object-cover object-top" data-testid={`legal-preview-${active}`} />
          </AnimatePresence>
        </div>
        <p className="px-4 py-3 text-xs text-slate-400 flex items-start gap-2 border-t border-white/10" data-testid="hero-shot-caption">
          <CheckCircle2 size={14} className="text-[#10B981] shrink-0 mt-0.5" /> {shot.caption}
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

export const Hero = ({ cfg, priceLabel }) => (
  <header className="relative overflow-hidden grain" data-testid="legal-hero">
    <Glow className="w-[720px] h-[720px] -top-64 -left-40 opacity-70" />
    <div className={`${WRAP} relative pt-12 sm:pt-16 lg:pt-20 pb-20 lg:pb-28 grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)] gap-14 lg:gap-12 items-center`}>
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
      <motion.div variants={fadeUp} initial="hidden" animate="visible" custom={2}><Showcase /></motion.div>
    </div>
  </header>
);
