import { Activity, BookOpenCheck, Building2, CreditCard, LayoutDashboard, Mail, MessageSquare, Newspaper, Scale, Settings, Share2, TicketPercent, Users } from "lucide-react";

export const AUDIT_TABS = [
  ["clientes-auditoria", "Clientes", "tab-clientes-auditoria-admin"],
  ["auditorias", "Auditorías", "tab-auditorias"],
  ["autorizaciones", "Autorizaciones", "tab-autorizaciones-admin"],
  ["documentos", "Documentos", "tab-documentos-admin"],
  ["ejemplos", "Archivos de ejemplo", "tab-ejemplos"],
];
export const AUDIT_KEYS = AUDIT_TABS.map(([key]) => key);

export const NAV_GROUPS = [
  { label: "", items: [
    { key: "resumen", label: "Inicio", icon: LayoutDashboard, testId: "tab-resumen", hint: "Lo más importante de tu negocio de un vistazo." },
  ] },
  { label: "Operación", items: [
    { key: "clientes-auditoria", match: AUDIT_KEYS, label: "Auditorías", icon: Building2, testId: "tab-auditorias-grupo", hint: "Clientes, auditorías de condominios, autorizaciones y documentos." },
    { key: "consultoria", label: "Consultoría", icon: Scale, testId: "tab-consultoria", hint: "Casos de asesoría legal y contable con el agente." },
  ] },
  { label: "Clientes y ventas", items: [
    { key: "clientes", label: "Usuarios", icon: Users, testId: "tab-clientes-admin", badge: "invoices", hint: "Cuentas registradas y boletas o facturas por emitir." },
    { key: "pagos", label: "Pagos", icon: CreditCard, testId: "tab-pagos-admin", hint: "Pagos recibidos y solicitudes por aprobar." },
    { key: "cupones", label: "Cupones", icon: TicketPercent, testId: "tab-cupones-admin", hint: "Descuentos y promociones de la asesoría." },
  ] },
  { label: "Bandeja", items: [
    { key: "mensajes", label: "Mensajes", icon: MessageSquare, testId: "tab-mensajes-admin", hint: "Mensajes del formulario de contacto." },
    { key: "reclamos", label: "Reclamos", icon: BookOpenCheck, testId: "tab-reclamos-admin", hint: "Libro de Reclamaciones y sus plazos de respuesta." },
    { key: "correos", label: "Correos", icon: Mail, testId: "tab-correos-admin", badge: "mail", hint: "Correos recibidos y enviados desde el panel." },
  ] },
  { label: "Contenido", items: [
    { key: "blog", label: "Blog", icon: Newspaper, testId: "tab-blog-admin", hint: "Artículos publicados en el sitio." },
    { key: "redes", label: "Redes sociales", icon: Share2, testId: "tab-redes-admin", hint: "Material listo para publicar." },
  ] },
  { label: "Sistema", items: [
    { key: "rendimiento", label: "Rendimiento", icon: Activity, testId: "tab-rendimiento-admin", badge: "perf", hint: "Estado del servidor y avisos." },
    { key: "configuracion", label: "Configuración", icon: Settings, testId: "tab-configuracion-admin", hint: "Ajustes de la plataforma, por secciones." },
  ] },
];

export const isActive = (item, section) => (item.match || [item.key]).includes(section);

export const findNav = (section) => {
  for (const group of NAV_GROUPS) {
    const item = group.items.find((i) => isActive(i, section));
    if (item) return { group: group.label, item };
  }
  return null;
};
