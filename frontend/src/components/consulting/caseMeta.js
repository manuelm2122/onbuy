export const STATUS_META = {
  activo: { label: "Activo", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  archivado: { label: "Archivado", cls: "bg-slate-100 text-slate-500 border-slate-200" },
  cerrado: { label: "Cerrado", cls: "bg-red-50 text-red-700 border-red-200" },
};

export const ACCEPT = ".pdf,.png,.jpg,.jpeg,.webp,.csv,.txt,.xlsx,.xls,.mp4,.mov,.webm,.avi,.mp3,.wav,.m4a,.ogg";

export const fmtDate = (iso) =>
  new Date(iso).toLocaleString("es-PE", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });

export const pillBtn =
  "inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-500 font-semibold px-2.5 sm:px-3 py-2 sm:py-1.5 rounded-full text-xs transition-colors";
