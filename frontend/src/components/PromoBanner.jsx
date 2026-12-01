import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Ticket, Copy, Check, Clock, X } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";

export const COUPON_KEY = "obs-coupon";
const DISMISS_KEY = "obs-promo-dismissed";

const daysLeft = (iso) => {
  if (!iso) return null;
  const end = new Date(`${iso}T23:59:59-05:00`).getTime();
  return Math.max(0, Math.ceil((end - Date.now()) / 86400000));
};

export const usePromo = () => {
  const [promo, setPromo] = useState(null);
  useEffect(() => {
    api.get("/public/promo").then(({ data }) => setPromo(data || null)).catch(() => {});
  }, []);
  return promo;
};

export const PromoBanner = ({ cta = true, className = "" }) => {
  const promo = usePromo();
  const [copied, setCopied] = useState(false);
  const [hidden, setHidden] = useState(false);

  if (!promo || hidden || sessionStorage.getItem(DISMISS_KEY) === promo.code) return null;
  const days = daysLeft(promo.expires_at);

  const save = () => {
    localStorage.setItem(COUPON_KEY, promo.code);
    navigator.clipboard?.writeText(promo.code).catch(() => {});
    setCopied(true);
    toast.success(`Cupón ${promo.code} guardado: se aplicará solo cuando vayas a pagar.`);
  };

  const dismiss = () => {
    sessionStorage.setItem(DISMISS_KEY, promo.code);
    setHidden(true);
  };

  return (
    <motion.div
      initial={{ y: -16, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ type: "spring", stiffness: 260, damping: 22 }}
      className={`relative bg-amber-400 text-[#0F172A] ${className}`}
      data-testid="promo-banner"
    >
      <div className="max-w-7xl mx-auto px-6 lg:px-10 py-4 pr-12 flex flex-col md:flex-row md:items-center gap-4">
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <motion.span animate={{ rotate: [-8, 8, -8] }} transition={{ duration: 2.4, repeat: Infinity }} className="shrink-0 mt-0.5">
            <Ticket size={26} strokeWidth={1.8} />
          </motion.span>
          <div className="min-w-0">
            <p className="font-heading font-black text-base sm:text-lg leading-tight" data-testid="promo-banner-label">
              {promo.text || `Oferta en asesoría legal y contable: ${promo.label}`}
            </p>
            <p className="text-xs font-medium mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
              {promo.text && <span>{promo.label}</span>}
              {promo.first_purchase_only && <span>Válido en tu primera compra</span>}
              {days !== null && (
                <span className="inline-flex items-center gap-1 font-bold" data-testid="promo-banner-countdown">
                  <Clock size={12} /> {days === 0 ? "Vence hoy" : days === 1 ? "Vence mañana" : `Quedan ${days} días`}
                </span>
              )}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3 shrink-0">
          <button
            type="button"
            onClick={save}
            data-testid="promo-banner-copy-btn"
            className="inline-flex items-center gap-2 border-2 border-dashed border-[#0F172A] bg-amber-300 hover:bg-white px-4 py-2 font-mono font-bold tracking-[0.2em] text-sm transition-colors"
          >
            {promo.code} {copied ? <Check size={15} /> : <Copy size={15} />}
          </button>
          {cta && (
            <Link to="/acceso" onClick={save} data-testid="promo-banner-cta" className="hidden sm:inline-flex bg-[#0F172A] hover:bg-slate-800 text-white font-semibold px-5 py-2.5 rounded-full text-xs transition-colors">
              Usar mi cupón
            </Link>
          )}
        </div>
      </div>
      <button type="button" onClick={dismiss} data-testid="promo-banner-close" title="Cerrar" className="absolute top-3 right-3 text-[#0F172A]/60 hover:text-[#0F172A] transition-colors">
        <X size={16} />
      </button>
    </motion.div>
  );
};
