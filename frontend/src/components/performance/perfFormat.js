export const fmtBytes = (n) => {
  if (n == null) return "—";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let v = n;
  let i = 0;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i += 1;
  }
  return `${v.toFixed(v >= 100 || i === 0 ? 0 : 1)} ${units[i]}`;
};

export const fmtRate = (n) => `${fmtBytes(n)}/s`;

export const fmtDuration = (seconds) => {
  if (seconds == null) return "—";
  const d = Math.floor(seconds / 86400);
  const h = Math.floor((seconds % 86400) / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  if (d > 0) return `${d} d ${h} h`;
  if (h > 0) return `${h} h ${m} min`;
  return m > 0 ? `${m} min` : "menos de 1 min";
};

export const fmtMs = (n) => (n == null ? "—" : n >= 1000 ? `${(n / 1000).toFixed(2)} s` : `${Math.round(n)} ms`);

export const fmtDateTime = (iso) =>
  new Date(iso).toLocaleString("es-PE", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });

export const levelOf = (percent, thresholds) =>
  percent >= thresholds.critical ? "critical" : percent >= thresholds.warning ? "warning" : "normal";

export const TONES = {
  normal: { label: "Normal", bar: "bg-emerald-500", text: "text-emerald-600", badge: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  warning: { label: "Atención", bar: "bg-amber-500", text: "text-amber-600", badge: "bg-amber-50 text-amber-700 border-amber-200" },
  critical: { label: "Crítico", bar: "bg-red-500", text: "text-red-600", badge: "bg-red-50 text-red-700 border-red-200" },
};

export const cardCls = "bg-white border border-slate-200 p-4 sm:p-5 min-w-0";
export const labelCls = "text-[10px] tracking-[0.2em] uppercase text-slate-500 font-semibold";
