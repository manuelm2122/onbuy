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
export const portalMessage = (token) => `Hola, este es tu enlace para seguir tu auditoría (cotización, pago y documentos): ${intakeUrl(token)}`;

export const PAYMENT_STATUS = {
  pendiente: { label: "Pendiente", cls: "bg-slate-100 text-slate-600" },
  reportado: { label: "Por verificar", cls: "bg-amber-50 text-amber-700" },
  aprobado: { label: "Aprobado", cls: "bg-emerald-50 text-emerald-700" },
};

export const BASE_DOCS = [
  "Estados de cuenta bancarios del periodo",
  "Recibos de cuotas de mantenimiento emitidos",
  "Relación de pagos de los propietarios",
  "Facturas y boletas de gastos",
  "Recibos de luz, agua y gas de áreas comunes",
  "Planilla y pagos del personal",
  "Contratos con proveedores y administradora",
  "Presupuesto aprobado del periodo",
  "Actas de asamblea y de junta directiva",
  "Balances o informes económicos presentados",
];

const bullets = (list) => list.map((d) => `• ${d}`).join("\n");

export const TEMPLATES = {
  enlace: {
    label: "Enviar enlace para completar datos",
    subject: (c) => `Datos para cotizar la auditoría de ${c.company}`,
    body: (c) => `Hola ${c.name}, para preparar la cotización de la auditoría de ${c.company} necesitamos algunos datos. Complétalos en este enlace (toma unos 3 minutos, no necesitas crear una cuenta):\n${c.url}`,
  },
  cotizacion: {
    label: "Enviar cotización",
    subject: (c) => `Cotización ${c.number} — auditoría de ${c.company}`,
    body: (c) => `Hola ${c.name}, ya está lista la cotización ${c.number} de la auditoría de ${c.company} por ${c.total} (IGV incluido), válida hasta el ${c.validUntil}.\n\nPuedes revisarla, descargarla en PDF y aceptarla en línea aquí:\n${c.url}`,
  },
  recordar_cotizacion: {
    label: "Recordar cotización sin respuesta",
    subject: (c) => `Tu cotización ${c.number} sigue disponible`,
    body: (c) => `Hola ${c.name}, te recordamos que la cotización ${c.number} por ${c.total} vence el ${c.validUntil}. Si tienes alguna duda, con gusto la resolvemos. Puedes aceptarla aquí:\n${c.url}`,
  },
  pago: {
    label: "Instrucciones de pago",
    subject: (c) => `Instrucciones de pago — cotización ${c.number}`,
    body: (c) => `Hola ${c.name}, gracias por aceptar la cotización ${c.number}. Para iniciar la auditoría realiza el pago en:\n${c.bank}\n\nLuego envíanos el voucher por WhatsApp y pulsa «He pagado» en tu enlace:\n${c.url}`,
  },
  documentos: {
    label: "Pago confirmado: pedir documentos",
    subject: (c) => `Pago confirmado — documentos para la auditoría de ${c.company}`,
    body: (c) => `Hola ${c.name}, confirmamos tu pago. Para empezar la auditoría de ${c.company} necesitamos estos documentos:\n${bullets(c.required)}\n\nSúbelos desde tu enlace, sin crear una cuenta:\n${c.url}`,
  },
  recordar_documentos: {
    label: "Recordar documentos pendientes",
    subject: (c) => `Documentos pendientes — auditoría de ${c.company}`,
    body: (c) => `Hola ${c.name}, para avanzar con la auditoría de ${c.company} aún nos falta recibir:\n${bullets(c.pending)}\n\nPuedes subirlos desde tu enlace:\n${c.url}`,
  },
  entrega: {
    label: "Entregar informe",
    subject: (c) => `Informe de auditoría de ${c.company}`,
    body: (c) => `Hola ${c.name}, el informe de la auditoría de ${c.company} está listo. Puedes descargarlo desde tu enlace, sin crear una cuenta:\n${c.url}\n\nSi quieres, coordinamos una reunión para revisarlo juntos.`,
  },
};

export const CHARGE_KINDS = { adelanto: "Adelanto", saldo: "Saldo", otro: "Otro" };
export const suggestRate = (tiers, units, years) => {
  const tier = [...tiers].sort((a, b) => a.up_to - b.up_to).find((t) => Number(units) <= t.up_to);
  return tier && Number(units) >= 1 ? tier.price * Math.max(1, Number(years) || 1) : null;
};
