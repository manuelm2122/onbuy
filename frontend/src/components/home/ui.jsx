export const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: (i = 0) => ({ opacity: 1, y: 0, transition: { duration: 0.5, delay: i * 0.07, ease: "easeOut" } }),
};

export const inView = { variants: fadeUp, initial: "hidden", whileInView: "visible", viewport: { once: true, margin: "-60px" } };

export const WRAP = "max-w-7xl mx-auto px-5 sm:px-6 lg:px-10";
export const CARD_LIGHT = "rounded-2xl border border-slate-200/80 bg-white shadow-sm shadow-slate-200/50";
export const CARD_DARK = "rounded-2xl border border-white/10 bg-white/[0.03]";
export const BTN_MAIN = "inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-7 py-3.5 rounded-full text-sm sm:text-base transition-colors";
export const nf = (v) => Number(v).toLocaleString("en-US");

export const Glow = ({ className = "" }) => (
  <div aria-hidden className={`pointer-events-none absolute rounded-full bg-[radial-gradient(closest-side,rgba(14,165,233,0.2),transparent)] ${className}`} />
);

export const SectionHead = ({ eyebrow, title, children, dark = false, className = "" }) => (
  <div className={`max-w-3xl ${className}`}>
    <p className={`text-xs tracking-[0.25em] uppercase font-semibold mb-4 ${dark ? "text-[#0EA5E9]" : "text-[#0284C7]"}`}>{eyebrow}</p>
    <h2 className={`font-heading font-black text-2xl sm:text-3xl lg:text-4xl tracking-tight ${dark ? "text-white" : "text-[#0F172A]"}`}>{title}</h2>
    {children && <p className={`mt-4 text-sm md:text-base leading-relaxed ${dark ? "text-slate-400" : "text-slate-600"}`}>{children}</p>}
  </div>
);
