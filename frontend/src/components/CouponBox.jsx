import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Ticket, BadgeCheck, Sparkles, X, Loader2 } from "lucide-react";

const SPARKS = [
  { x: -46, y: -22 }, { x: 44, y: -26 }, { x: -30, y: 24 }, { x: 36, y: 22 }, { x: 0, y: -34 }, { x: 4, y: 32 },
];

const AppliedTicket = ({ coupon, onRemove }) => (
  <motion.div
    initial={{ scale: 0.85, opacity: 0, rotate: -2 }}
    animate={{ scale: 1, opacity: 1, rotate: 0 }}
    exit={{ scale: 0.9, opacity: 0 }}
    transition={{ type: "spring", stiffness: 380, damping: 18 }}
    className="relative flex items-center gap-3 border-2 border-dashed border-emerald-400 bg-emerald-50 p-4"
    data-testid="coupon-applied"
  >
    {SPARKS.map((s, i) => (
      <motion.span
        key={i}
        initial={{ x: 0, y: 0, opacity: 1, scale: 0.4 }}
        animate={{ x: s.x, y: s.y, opacity: 0, scale: 1.2 }}
        transition={{ duration: 0.9, delay: 0.05 * i, ease: "easeOut" }}
        className="pointer-events-none absolute left-8 top-1/2 text-amber-400"
      >
        <Sparkles size={14} />
      </motion.span>
    ))}
    <BadgeCheck size={30} className="text-emerald-600 shrink-0" strokeWidth={1.6} />
    <div className="flex-1 min-w-0">
      <p className="text-[10px] tracking-[0.18em] uppercase font-semibold text-emerald-700">Cupón aplicado</p>
      <p className="font-heading font-black text-[#0F172A] text-base tracking-wide" data-testid="coupon-applied-code">{coupon.code}</p>
      <p className="text-xs text-emerald-800">{coupon.label}</p>
    </div>
    {coupon.discount_usd > 0 && (
      <div className="text-right shrink-0">
        <p className="text-[10px] uppercase tracking-wide text-emerald-700">Ahorras</p>
        <p className="font-heading font-black text-xl text-emerald-600" data-testid="coupon-savings">US$ {coupon.discount_usd.toFixed(2)}</p>
      </div>
    )}
    <button type="button" onClick={onRemove} data-testid="coupon-remove-btn" title="Quitar cupón" className="absolute top-1.5 right-1.5 text-emerald-700/60 hover:text-red-600 transition-colors">
      <X size={14} />
    </button>
  </motion.div>
);

export const CouponBox = ({ applied, promo, error, onApply, onRemove }) => {
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);

  const apply = async (value) => {
    if (!value.trim() || busy) return;
    setBusy(true);
    const ok = await onApply(value.trim().toUpperCase());
    setBusy(false);
    if (ok) setCode("");
  };

  return (
    <div data-testid="coupon-box">
      <AnimatePresence mode="wait">
        {applied ? (
          <AppliedTicket key="applied" coupon={applied} onRemove={onRemove} />
        ) : (
          <motion.div key="form" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <label className="flex items-center gap-1.5 text-xs font-semibold text-[#0F172A]">
              <Ticket size={14} className="text-[#0284C7]" /> ¿Tienes un cupón de descuento?
            </label>
            <div className="mt-2 flex gap-2">
              <input
                value={code}
                onChange={(e) => setCode(e.target.value.toUpperCase())}
                onKeyDown={(e) => e.key === "Enter" && apply(code)}
                placeholder="Escribe tu código"
                maxLength={24}
                data-testid="coupon-input"
                className="flex-1 min-w-0 border border-dashed border-slate-400 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm font-mono tracking-widest uppercase bg-white transition-colors"
              />
              <button
                type="button"
                onClick={() => apply(code)}
                disabled={busy || !code.trim()}
                data-testid="coupon-apply-btn"
                className="shrink-0 inline-flex items-center gap-1.5 bg-[#0F172A] hover:bg-slate-800 disabled:opacity-50 text-white font-semibold px-5 rounded-full text-xs transition-colors"
              >
                {busy && <Loader2 size={13} className="animate-spin" />} Aplicar
              </button>
            </div>
            {error && <p className="mt-2 text-xs text-red-600" data-testid="coupon-error">{error}</p>}
            {promo && (
              <motion.button
                type="button"
                onClick={() => apply(promo.code)}
                animate={{ scale: [1, 1.02, 1] }}
                transition={{ duration: 1.8, repeat: Infinity }}
                data-testid="coupon-promo-chip"
                className="mt-3 w-full flex items-center gap-2 bg-amber-100 border border-amber-300 hover:bg-amber-200 text-amber-900 text-xs text-left px-3 py-2.5 transition-colors"
              >
                <Sparkles size={15} className="shrink-0 text-amber-600" />
                <span className="flex-1">
                  Cupón disponible <b className="font-mono tracking-wider">{promo.code}</b>: {promo.label}
                </span>
                <b className="shrink-0 underline">Usarlo</b>
              </motion.button>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
