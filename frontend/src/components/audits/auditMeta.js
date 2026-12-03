export const STAGES = {
  prospecto: { label: "Prospecto", cls: "bg-sky-50 text-sky-700" },
  datos_recibidos: { label: "Datos recibidos", cls: "bg-indigo-50 text-indigo-700" },
  cotizado: { label: "Cotizado", cls: "bg-violet-50 text-violet-700" },
  aceptado: { label: "Aceptado", cls: "bg-teal-50 text-teal-700" },
  en_proceso: { label: "En proceso", cls: "bg-amber-50 text-amber-700" },
  entregado: { label: "Entregado", cls: "bg-emerald-50 text-emerald-700" },
  cerrado: { label: "Cerrado", cls: "bg-slate-100 text-slate-600" },
};

export const QUOTE_STATUS = {
  borrador: { label: "Borrador", cls: "bg-slate-100 text-slate-600" },
  enviada: { label: "Enviada", cls: "bg-sky-50 text-sky-700" },
  aceptada: { label: "Aceptada", cls: "bg-emerald-50 text-emerald-700" },
  rechazada: { label: "Rechazada", cls: "bg-red-50 text-red-700" },
  vencida: { label: "Vencida", cls: "bg-amber-50 text-amber-700" },
  anulada: { label: "Anulada", cls: "bg-slate-100 text-slate-500" },
};

export const LINK_STATE = {
  pendiente: { label: "Pendiente", cls: "bg-amber-50 text-amber-700" },
  completado: { label: "Completado", cls: "bg-emerald-50 text-emerald-700" },
  vencido: { label: "Vencido", cls: "bg-slate-100 text-slate-600" },
  anulado: { label: "Anulado", cls: "bg-slate-100 text-slate-500" },
};

export const EMPTY_CLIENT = {
  full_name: "", dni: "", phone: "", email: "", position: "", company_name: "", company_ruc: "", company_address: "",
  district: "", units: "", period: "", purpose: "", docs_available: "", billing_doc: "", status: "prospecto", notes: "",
};

export const labelCls = "text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold";
export const inputCls = "mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white";
export const cardCls = "bg-white border border-slate-200 p-4 sm:p-6 min-w-0";
export const badgeCls = "shrink-0 text-[10px] font-bold tracking-[0.1em] uppercase px-2 py-0.5 rounded-full";

export const money = (v) => `S/ ${Number(v).toLocaleString("es-PE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
export const fmtDate = (iso) => new Date(iso).toLocaleDateString("es-PE", { day: "2-digit", month: "short", year: "numeric" });
export const fmtDateTime = (iso) => new Date(iso).toLocaleString("es-PE", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
export const intakeUrl = (token) => `${window.location.origin}/auditoria/datos/${token}`;
export const intakeMessage = (token) =>
  `Hola, para preparar la cotización de tu auditoría necesitamos algunos datos. Complétalos en este enlace (toma unos 3 minutos): ${intakeUrl(token)}`;
