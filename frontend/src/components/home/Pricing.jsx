import { Link } from "react-router-dom";
import { ArrowRight, Banknote, CheckCircle2, ChevronDown, CreditCard, Gift, PlusCircle } from "lucide-react";
import { CreditsGuide } from "@/components/CreditsGuide";
import { BTN_MAIN, CARD_DARK, CARD_LIGHT, Glow, SectionHead, WRAP, nf } from "@/components/home/ui";

const INCLUDED = ["Los 4 pilares completos", "Herramientas del expediente a 0 créditos", "Documentos en PDF y Word", "Un solo saldo para todos tus casos"];

export const Pricing = ({ cfg, priceLabel }) => {
  const extraPrice = `US$ ${Number(cfg.price_extra_usd).toFixed(2)}`;
  const side = [
    cfg.trial_credits > 0 && [Gift, "Prueba gratis", `${cfg.trial_credits} créditos al crear tu cuenta, sin tarjeta.`, "pricing-trial"],
    [PlusCircle, "¿Necesitas más?", `${nf(cfg.extra_credits)} créditos adicionales por ${extraPrice}, que se suman a tu saldo.`, "pricing-extra"],
    [CreditCard, "PayPal", "Activación inmediata.", "pricing-paypal"],
    [Banknote, "Depósito o transferencia", "En soles o dólares, con CCI desde cualquier banco o billetera. Se activa al confirmar tu abono.", "pricing-bank"],
  ].filter(Boolean);
  return (
    <section id="precios" className="relative overflow-hidden bg-[#020617] py-20 lg:py-28 scroll-mt-16" data-testid="legal-pricing">
      <Glow className="w-[680px] h-[680px] -top-60 left-1/4 opacity-60" />
      <div className={`${WRAP} relative`}>
        <SectionHead dark eyebrow="Precios" title="Un pago único, para todos tus casos. Sin mensualidades." />
        <div className="mt-12 grid lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] gap-4">
          <div className="rounded-2xl border border-[#0EA5E9]/40 bg-gradient-to-b from-[#0EA5E9]/10 to-transparent p-6 sm:p-8 flex flex-col">
            <p className="text-xs tracking-[0.2em] uppercase font-semibold text-sky-300">Créditos para tus casos</p>
            <p className="mt-4 font-heading font-black text-5xl sm:text-6xl text-white" data-testid="legal-price">{priceLabel}</p>
            <p className="mt-2 text-sm text-slate-300" data-testid="legal-price-credits">Pago único · {nf(cfg.chat_credits)} créditos de uso del agente</p>
            <ul className="mt-6 space-y-2.5 flex-1">
              {INCLUDED.map((t) => (
                <li key={t} className="flex items-start gap-2.5 text-sm text-slate-200"><CheckCircle2 size={16} className="text-[#10B981] shrink-0 mt-0.5" /> {t}</li>
              ))}
            </ul>
            <Link to="/acceso" data-testid="legal-pricing-cta" className={`${BTN_MAIN} mt-8`}>
              {cfg.trial_credits > 0 ? "Empezar con la prueba gratis" : "Contratar ahora"} <ArrowRight size={18} />
            </Link>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            {side.map(([Icon, title, desc, testid]) => (
              <div key={title} className={`${CARD_DARK} p-5 sm:p-6`} data-testid={testid}>
                <Icon size={22} strokeWidth={1.6} className="text-[#0EA5E9]" />
                <h3 className="font-heading font-bold text-base text-white mt-3">{title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed mt-1.5">{desc}</p>
              </div>
            ))}
          </div>
        </div>
        <p className="mt-6 text-xs text-slate-500 leading-relaxed max-w-3xl" data-testid="legal-price-detail">
          Se paga en dólares o su equivalente en soles al tipo de cambio del día. Esta asesoría es orientación informativa y no
          reemplaza el patrocinio de un abogado colegiado en un proceso judicial.
        </p>
      </div>
    </section>
  );
};

export const CreditsSummary = ({ guide }) => {
  const tiles = guide && [
    ["Pregunta corta", `~${guide.examples.short}`],
    ["Carta notarial o análisis de un PDF", `~${guide.examples.document}`],
    ["Imagen generada con IA", `${guide.image_credits}`],
    ["Calculadoras, plazos, citas, expediente y ZIP", "0"],
  ];
  return (
    <section id="creditos" className="bg-white text-[#0F172A] py-20 lg:py-24 scroll-mt-16" data-testid="legal-credits">
      <div className={`${WRAP} grid lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] gap-10 lg:gap-16`}>
        <SectionHead eyebrow="Créditos" title="Pagas por el trabajo real de la IA, no por cantidad de mensajes">
          Una pregunta corta gasta poco; redactar un documento largo gasta más. Siempre ves cuánto usó cada respuesta.
        </SectionHead>
        <div>
          {tiles && (
            <div className="grid grid-cols-2 gap-3" data-testid="credits-summary">
              {tiles.map(([label, value], i) => (
                <div key={label} className={`${CARD_LIGHT} p-4 sm:p-5`} data-testid={`credits-tile-${i}`}>
                  <p className={`font-heading font-black text-2xl sm:text-3xl ${value === "0" ? "text-[#10B981]" : "text-[#0284C7]"}`}>{value}</p>
                  <p className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">créditos</p>
                  <p className="text-sm text-slate-600 leading-snug mt-2">{label}</p>
                </div>
              ))}
            </div>
          )}
          <details className={`${CARD_LIGHT} mt-3 group`} data-testid="credits-detail">
            <summary className="cursor-pointer list-none px-5 py-4 flex items-center justify-between gap-3 text-sm font-semibold" data-testid="credits-detail-toggle">
              Ver el detalle completo de cómo se gastan
              <ChevronDown size={18} className="text-slate-400 group-open:rotate-180 transition-transform" />
            </summary>
            <div className="px-5 pb-5"><CreditsGuide guide={guide} /></div>
          </details>
        </div>
      </div>
    </section>
  );
};
