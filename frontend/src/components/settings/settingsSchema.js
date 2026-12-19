import { Bot, Building2, Coins, CreditCard, DatabaseBackup, KeyRound, Mail, Sparkles } from "lucide-react";

const MODELS = ["gemini-4-neon", "gemini-4-carbon", "gemini-3.1-pro-preview", "gemini-3.1-flash-lite", "gemini-2.5-flash"];
const IMAGE_MODELS = ["gemini-3.1-flash-image-preview", "gemini-3-pro-image-preview", "gemini-2.5-flash-image"];
const IMAGE_PRICE_USD = { "gemini-3.1-flash-image-preview": 0.07, "gemini-3-pro-image-preview": 0.14, "gemini-2.5-flash-image": 0.04 };

const imageHint = (s) => {
  const model = (s.image_model || "gemini-3.1-flash-image-preview").trim();
  const price = IMAGE_PRICE_USD[model];
  const base = "Lo que se le descuenta al cliente por cada imagen generada. Se le informa en el chat, en la guía de créditos y antes de aprobar una imagen.";
  if (!price) return `${base} Modelo sin precio de referencia: revisa la página de precios de Google.`;
  return `${base} Sugerido para ${model}: ${Math.ceil(price / (parseFloat(s.credit_usd) || 0.004))} créditos (cuesta aprox. US$ ${price.toFixed(2)} por imagen; confirma el precio vigente en Google).`;
};
const vertexOn = (s) => s.llm_provider === "vertex" || s.vertex_json_saved;

export const SECTIONS = [
  { key: "ia", label: "Inteligencia artificial", icon: Sparkles, description: "Proveedor, claves y modelo que usa cada tarea. Los cambios se aplican de inmediato, sin reiniciar.", fields: [
    { f: "llm_provider", label: "Proveedor de IA activo", type: "select", wide: true, def: "emergent", choices: [["emergent", "Universal Key de Emergent"], ["google", "Google Gemini — API Key propia"], ["vertex", "Google Vertex AI — cuenta de servicio (JSON)"]],
      hint: "Con «Universal Key» usas el saldo de tu clave de Emergent, sin cuenta de Google. Con «Google Gemini» usas tu API Key de aistudio.google.com. Con «Vertex AI» usas una cuenta de servicio de Google Cloud (archivo JSON), ideal si tu organización no permite crear API keys." },
    { f: "llm_key", label: "API Key de IA (Emergent LLM Key)", type: "secret", wide: true, saved: (s) => s.llm_key_masked, ph: "sk-emergent-…", hint: "Se usa cuando el proveedor activo es «Universal Key de Emergent»." },
    { f: "google_api_key", label: "API Key de Google Gemini", type: "secret", wide: true, optional: true, saved: (s) => s.google_key_masked, ph: "AIza…", hint: "Obtén tu clave en aistudio.google.com → «Get API key». Solo se usa si el proveedor activo es «Google Gemini»." },
    { f: "vertex_service_account_json", label: "JSON de la cuenta de servicio (Vertex AI)", type: "secret", rows: 5, wide: true, show: vertexOn, saved: (s) => s.vertex_json_saved && (s.vertex_client_email || "cuenta de servicio"), ph: '{"type": "service_account", "project_id": "...", "private_key": "...", "client_email": "..."}',
      hint: "Pega el contenido COMPLETO del archivo .json descargado de Google Cloud (IAM → Cuentas de servicio → Claves → Crear clave JSON). La cuenta necesita el rol «Usuario de Vertex AI» y la API de Vertex AI habilitada en el proyecto." },
    { f: "vertex_project", label: "Project ID de Google Cloud", show: vertexOn, skipEmpty: true, ph: "mi-proyecto-123456", hint: "Se autocompleta desde el JSON si lo dejas vacío" },
    { f: "vertex_location", label: "Región de Vertex AI", show: vertexOn, skipEmpty: true, ph: "us-central1", hint: "Ej.: us-central1, southamerica-east1" },
    { heading: "Modelos por tarea" },
    { f: "ai_model", label: "Modelo de consultoría (chat de casos)", options: MODELS, trim: true, ph: "gemini-4-neon", hint: "Responde al cliente en los casos. Elige de la lista o escribe otro. Si lo cambias, actualiza las tarifas de tokens en «Créditos y precios»: de ellas depende cuántos créditos gasta cada respuesta." },
    { f: "memory_model", label: "Modelo de lectura rápida de contexto", options: MODELS, trim: true, ph: "gemini-3.1-flash-lite", hint: "Tarea simple y barata: mantiene la ficha del caso, resume cada archivo al subirlo, elige qué archivos releer y clasifica documentos de auditoría. Su costo lo asume la empresa." },
    { f: "audit_model", label: "Modelo de auditorías", options: MODELS, trim: true, ph: "gemini-4-carbon", hint: "Redacta el informe de auditoría de condominios." },
    { f: "image_model", label: "Modelo de imágenes (Imagen IA de los casos)", options: IMAGE_MODELS, trim: true, ph: "gemini-3.1-flash-image-preview", hint: "Crea los diagramas e ilustraciones del botón «Imagen IA». Debe ser un modelo de Gemini que genere imágenes; los modelos de texto no sirven. Vacío = gemini-3.1-flash-image-preview." },
  ] },
  { key: "creditos", label: "Créditos y precios", icon: Coins, description: "Lo que paga el cliente por la asesoría, cuántos créditos recibe y cuánto cuesta cada crédito.", fields: [
    { heading: "Planes de la asesoría" },
    { f: "price_chat_usd", label: "Precio de la primera compra (US$)", num: "float", def: 15.99, hint: "Asesoría legal y contable: primera compra de créditos del cliente (saldo para todos sus casos)" },
    { f: "chat_credits", label: "Créditos de la primera compra", num: "int", def: 1200, hint: "Sugerido: 1200. Costo máximo de IA = créditos × costo por crédito" },
    { f: "price_extra_usd", label: "Precio paquete adicional (US$)", num: "float", def: 7.99 },
    { f: "extra_credits", label: "Créditos del paquete adicional", num: "int", def: 600, hint: "Sugerido: 600" },
    { f: "trial_credits", label: "Créditos de prueba gratis", num: "int", min0: true, hint: "Una sola vez por cuenta, al crear su primer caso; sirven para todos sus casos. 0 = sin prueba. Sugerido: 50" },
    { f: "image_credits", label: "Créditos por imagen generada", num: "int", def: 13, ph: "13", hint: imageHint },
    { heading: "Costo real de la IA" },
    { f: "credit_usd", label: "Costo de IA por crédito (US$)", num: "float", def: 0.004, hint: "Cada crédito cubre este costo real de IA. Con 0.004 y 1200 créditos, el costo máximo de IA por chat es US$ 4.80 (30% del precio). Cambiarlo no altera los créditos ya entregados." },
    { f: "ai_price_in_usd", label: "Tokens leídos (US$ por millón)", num: "float", def: 3, hint: "Tarifa de entrada del modelo de consultoría. Revísala en la página de precios de Google cuando cambies de modelo. gemini-4-neon: 3 · gemini-3.1-pro-preview: 2" },
    { f: "ai_price_out_usd", label: "Tokens escritos (US$ por millón)", num: "float", def: 15, hint: "Tarifa de salida, incluye el razonamiento del modelo. gemini-4-neon: 15 · gemini-3.1-pro-preview: 12" },
    { f: "ai_search_usd", label: "Precio por búsqueda de Google (US$)", num: "float", min0: true, hint: "Google cobra US$ 14 por cada 1000 búsquedas (0.014). Solo se puede contar con API key de Google o Vertex; con la Universal Key de Emergent no se registra." },
    { heading: "Espacio de archivos por caso" },
    { f: "upload_cap_trial_mb", label: "En prueba gratis (MB)", num: "float", def: 25, hint: "Total por caso entre chat, hechos y pagos. Sugerido: 25" },
    { f: "upload_cap_paid_mb", label: "En chat pagado (MB)", num: "float", def: 500, hint: "Total por caso (cada archivo sigue limitado a 50 MB). Sugerido: 500" },
  ] },
  { key: "pagos", label: "Pagos", icon: CreditCard, description: "Cobro con PayPal y cuentas para depósito o transferencia.", fields: [
    { heading: "PayPal", note: "Credenciales de tu app en developer.paypal.com. En modo sandbox los pagos son de prueba (sin dinero real); cambia a live con las credenciales de producción cuando estés listo para cobrar." },
    { f: "paypal_client_id", label: "Client ID de PayPal", wide: true, ph: "Ae68…" },
    { f: "paypal_secret", label: "Secret Key de PayPal", type: "secret", wide: true, saved: (s) => s.paypal_secret_masked, ph: "EEY5…" },
    { f: "paypal_mode", label: "Modo", type: "select", def: "sandbox", choices: [["sandbox", "Sandbox (pruebas)"], ["live", "Live (producción)"]] },
    { heading: "Depósito o transferencia" },
    { f: "bank_account_pen", label: "Cuenta bancaria en soles", hint: "Se muestra al cliente que paga por depósito o transferencia" },
    { f: "bank_account_usd", label: "Cuenta bancaria en dólares" },
  ] },
  { key: "correo", label: "Correo y reclamos", icon: Mail, description: "Envío de correos con Resend, Libro de Reclamaciones y bandeja de correos del panel.", fields: [
    { f: "resend_api_key", label: "API Key de Resend", type: "secret", wide: true, saved: (s) => s.resend_key_masked, ph: "re_…", hint: "Para la bandeja de correos debe tener acceso completo, no solo de envío." },
    { f: "resend_sender", label: "Remitente (from)", hint: "Debe ser de un dominio verificado en Resend. En modo prueba: onboarding@resend.dev" },
    { f: "contact_email", label: "Email de contacto" },
    { f: "complaints_notify_email", label: "Email de notificación de reclamos", hint: "Aquí recibirás cada nuevo reclamo o queja" },
    { heading: "Bandeja de correos del panel", note: "Para recibir, crea en Resend un webhook con el evento email.received hacia esta dirección y pega abajo su clave de firma:" },
    { code: () => `${window.location.origin}/api/webhooks/resend`, testId: "settings-webhook-url" },
    { f: "mail_addresses", label: "Direcciones para enviar", wide: true, ph: "contacto@tudominio.com, ventas@tudominio.com", hint: "Separadas por coma. Deben ser del dominio verificado en Resend. Si lo dejas vacío se usa el remitente." },
    { f: "forward_email", label: "Reenviar copia a", type: "email", wide: true, ph: "tucorreo@gmail.com", hint: "Cada correo recibido y cada mensaje del formulario de contacto se reenvía aquí. Usa un correo externo (Gmail, Outlook), no uno de este dominio. Vacío = sin reenvío de correos." },
    { f: "resend_webhook_secret", label: "Clave de firma del webhook", type: "secret", wide: true, optional: true, saved: (s) => s.resend_webhook_secret_masked, ph: "whsec_…" },
  ] },
  { key: "web", label: "Chat web y WhatsApp", icon: Bot, description: "Lo que ve el visitante en las páginas públicas.", fields: [
    { heading: "Botón flotante de WhatsApp", note: "El visitante elige el servicio que le interesa y se abre el chat con el mensaje ya escrito." },
    { f: "whatsapp_enabled", label: "Mostrar el botón de WhatsApp en la web", type: "switch", wide: true },
    { f: "whatsapp_number", label: "Número de WhatsApp", ph: "51999888777", hint: "Con código de país, solo dígitos. Ej.: 51 + número" },
    { f: "whatsapp_message", label: "Mensaje inicial", hint: "Usa {servicio} donde debe ir el servicio elegido" },
    { heading: "Chat de atención al cliente (IA)", note: "Responde solo sobre OnBuySolutions, Gusto Peruano, Hoteles QR y Tienda Fácil QR. Usa el proveedor de IA activo, con su propio modelo económico." },
    { f: "assistant_enabled", label: "Mostrar el chat en la web", type: "switch", wide: true },
    { f: "assistant_model", label: "Modelo del chat", trim: true, ph: "gemini-2.5-flash", hint: "Modelo económico y rápido. Vacío = gemini-2.5-flash. Con API Key propia de Google también puedes usar gemini-2.5-flash-lite (aún más barato); la Universal Key de Emergent no lo admite." },
    { f: "assistant_daily_limit", label: "Máximo de mensajes por día", num: "int", def: 1500, hint: "Tope total de consultas diarias entre todos los visitantes, para controlar el gasto" },
    { f: "assistant_extra_info", label: "Información adicional para el asistente", type: "textarea", rows: 5, maxLength: 4000, wide: true, ph: "Ej.: precios de planes de Gusto Peruano y Hoteles QR, horarios de atención, promociones vigentes…", hint: "El asistente ya conoce los servicios y los precios de la asesoría legal. Agrega aquí datos que cambien seguido." },
  ] },
  { key: "empresa", label: "Empresa", icon: Building2, description: "Datos que pre-llenan el generador de documentos (contratos, propuestas, recibos).", fields: [
    { f: "empresa_razon_social", label: "Razón social" },
    { f: "empresa_ruc", label: "RUC", ph: "20XXXXXXXXX" },
    { f: "empresa_representante", label: "Representante legal" },
    { f: "empresa_dni", label: "DNI del representante" },
    { f: "empresa_direccion", label: "Dirección fiscal" },
    { f: "empresa_ciudad", label: "Ciudad" },
    { heading: "Montos referenciales de auditoría", note: "Solo pre-llenan el generador de documentos. No se muestran en la web." },
    { f: "price_small", label: "Plan pequeño (S/)", num: "float", def: 1100 },
    { f: "price_medium", label: "Plan mediano-grande (S/)", num: "float", def: 2100 },
  ] },
  { key: "seguridad", label: "Seguridad", icon: KeyRound, description: "Contraseña de tu cuenta de administrador.", custom: "password" },
  { key: "respaldo", label: "Copia de seguridad", icon: DatabaseBackup, description: "Exporta o restaura todos los datos de la plataforma.", custom: "backup" },
];

const visible = (section, s) => (section.fields || []).filter((x) => x.f && (!x.show || x.show(s)));
const norm = (field, values) => (field.type === "switch" ? String(!!values[field.f]) : String(values[field.f] ?? field.def ?? ""));

export const isDirty = (section, s, saved, secrets) =>
  visible(section, s).some((x) => (x.type === "secret" ? !!(secrets[x.f] || "").trim() : norm(x, s) !== norm(x, saved)));

export const buildPayload = (section, s, secrets) => {
  const out = {};
  visible(section, s).forEach((x) => {
    const raw = s[x.f];
    if (x.type === "secret") {
      if ((secrets[x.f] || "").trim()) out[x.f] = secrets[x.f].trim();
    } else if (x.type === "switch") out[x.f] = !!raw;
    else if (x.num) {
      const n = x.num === "int" ? parseInt(raw, 10) : parseFloat(raw);
      out[x.f] = x.min0 ? Math.max(0, n || 0) : n || x.def;
    } else if (x.skipEmpty) {
      if (raw) out[x.f] = raw;
    } else out[x.f] = x.trim ? String(raw || "").trim() : raw ?? x.def ?? "";
  });
  return out;
};

export const sectionFields = (section) => (section.fields || []).filter((x) => x.f).map((x) => x.f);
