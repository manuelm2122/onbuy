import { useEffect, useState } from "react";
import { KeyRound, Settings2, Building2, Save, MessageCircle, Mail, Bot } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { BackupPanel } from "@/components/BackupPanel";

const MODELS = ["gemini-4-neon", "gemini-4-carbon", "gemini-3.1-pro-preview", "gemini-3.1-flash-lite", "gemini-2.5-flash"];
const IMAGE_MODELS = ["gemini-3.1-flash-image-preview", "gemini-3-pro-image-preview", "gemini-2.5-flash-image"];

const IMAGE_PRICE_USD = { "gemini-3.1-flash-image-preview": 0.07, "gemini-3-pro-image-preview": 0.14, "gemini-2.5-flash-image": 0.04 };
const imageHint = (s) => {
  const price = IMAGE_PRICE_USD[(s.image_model || "gemini-3.1-flash-image-preview").trim()];
  const base = "Lo que se le descuenta al cliente por cada imagen generada. Se le informa en el chat, en la guía de créditos y antes de aprobar una imagen.";
  if (!price) return `${base} Modelo sin precio de referencia: revisa la página de precios de Google.`;
  return `${base} Sugerido para ${(s.image_model || "gemini-3.1-flash-image-preview").trim()}: ${Math.ceil(price / (parseFloat(s.credit_usd) || 0.004))} créditos (cuesta aprox. US$ ${price.toFixed(2)} por imagen; confirma el precio vigente en Google).`;
};

const Input = ({ label, field, value, onChange, type = "text", placeholder, hint, options }) => (
  <div>
    <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">{label}</label>
    <input
      type={type}
      value={value ?? ""}
      onChange={(e) => onChange(field, e.target.value)}
      placeholder={placeholder || label}
      list={options ? `options-${field}` : undefined}
      data-testid={`settings-${field}-input`}
      className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white"
    />
    {options && (
      <datalist id={`options-${field}`}>
        {options.map((o) => (
          <option key={o} value={o} />
        ))}
      </datalist>
    )}
    {hint && <p className="text-[10px] text-slate-400 mt-1">{hint}</p>}
  </div>
);

export const AdminSettings = () => {
  const [s, setS] = useState(null);
  const [llmKey, setLlmKey] = useState("");
  const [googleKey, setGoogleKey] = useState("");
  const [vertexJson, setVertexJson] = useState("");
  const [resendKey, setResendKey] = useState("");
  const [webhookSecret, setWebhookSecret] = useState("");
  const [paypalSecret, setPaypalSecret] = useState("");
  const [saving, setSaving] = useState(false);
  const [pw, setPw] = useState({ current: "", next: "", confirm: "" });
  const [changingPw, setChangingPw] = useState(false);

  useEffect(() => {
    api
      .get("/admin/settings")
      .then(({ data }) => setS(data))
      .catch(() => toast.error("No se pudo cargar la configuración"));
  }, []);

  const set = (field, value) => setS((prev) => ({ ...prev, [field]: value }));

  const save = async () => {
    setSaving(true);
    try {
      const payload = {
        ai_model: (s.ai_model || "").trim(),
        memory_model: (s.memory_model || "").trim(),
        audit_model: (s.audit_model || "").trim(),
        image_model: (s.image_model || "").trim(),
        image_credits: parseInt(s.image_credits, 10) || 13,
        price_small: parseFloat(s.price_small) || 1100,
        price_medium: parseFloat(s.price_medium) || 2100,
        credit_usd: parseFloat(s.credit_usd) || 0.004,
        ai_price_in_usd: parseFloat(s.ai_price_in_usd) || 3,
        ai_price_out_usd: parseFloat(s.ai_price_out_usd) || 15,
        ai_search_usd: Math.max(0, parseFloat(s.ai_search_usd) || 0),
        upload_cap_trial_mb: parseFloat(s.upload_cap_trial_mb) || 25,
        upload_cap_paid_mb: parseFloat(s.upload_cap_paid_mb) || 500,
        price_chat_usd: parseFloat(s.price_chat_usd) || 15.99,
        chat_credits: parseInt(s.chat_credits, 10) || 1200,
        price_extra_usd: parseFloat(s.price_extra_usd) || 7.99,
        extra_credits: parseInt(s.extra_credits, 10) || 600,
        trial_credits: Math.max(0, parseInt(s.trial_credits, 10) || 0),
        bank_account_pen: s.bank_account_pen || "",
        bank_account_usd: s.bank_account_usd || "",
        contact_email: s.contact_email,
        empresa_razon_social: s.empresa_razon_social,
        empresa_ruc: s.empresa_ruc,
        empresa_representante: s.empresa_representante,
        empresa_dni: s.empresa_dni,
        empresa_direccion: s.empresa_direccion,
        empresa_ciudad: s.empresa_ciudad,
      };
      payload.llm_provider = s.llm_provider || "emergent";
      payload.whatsapp_enabled = !!s.whatsapp_enabled;
      payload.whatsapp_number = s.whatsapp_number || "";
      payload.whatsapp_message = s.whatsapp_message || "";
      payload.assistant_enabled = !!s.assistant_enabled;
      payload.assistant_model = (s.assistant_model || "").trim();
      payload.assistant_daily_limit = parseInt(s.assistant_daily_limit, 10) || 1500;
      payload.assistant_extra_info = s.assistant_extra_info || "";
      if (llmKey.trim()) payload.llm_key = llmKey.trim();
      if (googleKey.trim()) payload.google_api_key = googleKey.trim();
      if (vertexJson.trim()) payload.vertex_service_account_json = vertexJson.trim();
      if (s.vertex_project) payload.vertex_project = s.vertex_project;
      if (s.vertex_location) payload.vertex_location = s.vertex_location;
      if (resendKey.trim()) payload.resend_api_key = resendKey.trim();
      if (webhookSecret.trim()) payload.resend_webhook_secret = webhookSecret.trim();
      payload.mail_addresses = s.mail_addresses || "";
      payload.forward_email = s.forward_email || "";
      if (paypalSecret.trim()) payload.paypal_secret = paypalSecret.trim();
      payload.resend_sender = s.resend_sender;
      payload.complaints_notify_email = s.complaints_notify_email;
      payload.paypal_client_id = s.paypal_client_id;
      payload.paypal_mode = s.paypal_mode;
      await api.put("/admin/settings", payload);
      toast.success("Configuración guardada. Los cambios se aplican de inmediato.");
      setLlmKey("");
      setGoogleKey("");
      setVertexJson("");
      setResendKey("");
      setWebhookSecret("");
      setPaypalSecret("");
      const { data } = await api.get("/admin/settings");
      setS(data);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setSaving(false);
    }
  };

  const changePassword = async (e) => {
    e.preventDefault();
    if (pw.next !== pw.confirm) {
      toast.error("La nueva contraseña y su confirmación no coinciden");
      return;
    }
    setChangingPw(true);
    try {
      const { data } = await api.post("/auth/change-password", {
        current_password: pw.current,
        new_password: pw.next,
      });
      toast.success(data.message);
      setPw({ current: "", next: "", confirm: "" });
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setChangingPw(false);
    }
  };

  if (!s)
    return (
      <div className="bg-white border border-slate-200 p-12 flex justify-center">
        <div className="w-6 h-6 border-2 border-[#0284C7] border-t-transparent rounded-full animate-spin" />
      </div>
    );

  return (
    <div className="grid lg:grid-cols-3 gap-6">
      {/* Cambio de contraseña */}
      <div className="bg-white border border-slate-200 p-6 h-fit">
        <div className="flex items-center gap-3">
          <KeyRound className="text-[#0284C7]" size={22} strokeWidth={1.5} />
          <h3 className="font-heading font-bold text-[#0F172A]">Cambiar contraseña</h3>
        </div>
        <form onSubmit={changePassword} className="mt-5 space-y-4">
          <div>
            <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Contraseña actual</label>
            <input
              required
              type="password"
              value={pw.current}
              onChange={(e) => setPw({ ...pw, current: e.target.value })}
              data-testid="password-current-input"
              className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors"
            />
          </div>
          <div>
            <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Nueva contraseña</label>
            <input
              required
              type="password"
              minLength={8}
              value={pw.next}
              onChange={(e) => setPw({ ...pw, next: e.target.value })}
              data-testid="password-new-input"
              className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors"
            />
          </div>
          <div>
            <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Confirmar nueva contraseña</label>
            <input
              required
              type="password"
              minLength={8}
              value={pw.confirm}
              onChange={(e) => setPw({ ...pw, confirm: e.target.value })}
              data-testid="password-confirm-input"
              className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors"
            />
          </div>
          <button
            type="submit"
            disabled={changingPw}
            data-testid="change-password-btn"
            className="w-full bg-[#0F172A] hover:bg-slate-800 disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors"
          >
            {changingPw ? "Actualizando…" : "Actualizar contraseña"}
          </button>
        </form>
      </div>

      {/* Variables de la plataforma */}
      <div className="lg:col-span-2 space-y-6">
        <div className="bg-white border border-slate-200 p-6">
          <div className="flex items-center gap-3">
            <Settings2 className="text-[#0284C7]" size={22} strokeWidth={1.5} />
            <h3 className="font-heading font-bold text-[#0F172A]">Variables de la plataforma</h3>
          </div>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            Estos valores se aplican de inmediato en toda la plataforma sin necesidad de tocar
            código: la clave de IA se usa en los análisis y clasificaciones, y los precios se
            reflejan en el landing.
          </p>
          <div className="mt-5 grid sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2">
              <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Proveedor de IA activo</label>
              <select
                value={s.llm_provider || "emergent"}
                onChange={(e) => set("llm_provider", e.target.value)}
                data-testid="settings-llm_provider-select"
                className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white"
              >
                <option value="emergent">Universal Key de Emergent</option>
                <option value="google">Google Gemini — API Key propia</option>
                <option value="vertex">Google Vertex AI — cuenta de servicio (JSON)</option>
              </select>
              <p className="text-[10px] text-slate-400 mt-1">
                Con "Universal Key" usas el saldo de tu clave de Emergent, sin cuenta de Google. Con "Google Gemini" usas tu API Key de aistudio.google.com. Con "Vertex AI" usas una cuenta de servicio de Google Cloud (archivo JSON) — ideal si tu organización no permite crear API keys.
              </p>
            </div>
            <div className="sm:col-span-2">
              <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">API Key de IA (Emergent LLM Key)</label>
              <input
                type="text"
                value={llmKey}
                onChange={(e) => setLlmKey(e.target.value)}
                placeholder={s.llm_key_masked ? `Actual: ${s.llm_key_masked} — escribe aquí para reemplazarla` : "sk-emergent-…"}
                data-testid="settings-llm_key-input"
                className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors font-mono"
              />
              <p className="text-[10px] text-slate-400 mt-1">
                Déjalo vacío para mantener la clave actual. Se usa cuando el proveedor activo es "Emergent Universal Key".
              </p>
            </div>
            <div className="sm:col-span-2">
              <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">API Key de Google Gemini (opcional)</label>
              <input
                type="text"
                value={googleKey}
                onChange={(e) => setGoogleKey(e.target.value)}
                placeholder={s.google_key_masked ? `Actual: ${s.google_key_masked} — escribe aquí para reemplazarla` : "AIza…"}
                data-testid="settings-google_api_key-input"
                className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors font-mono"
              />
              <p className="text-[10px] text-slate-400 mt-1">
                Obtén tu clave en aistudio.google.com → "Get API key". Solo se usa si el proveedor activo es "Google Gemini".
              </p>
            </div>
            {(s.llm_provider === "vertex" || s.vertex_json_saved) && (
              <>
                <div className="sm:col-span-2">
                  <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">JSON de la cuenta de servicio (Vertex AI)</label>
                  <textarea
                    rows={5}
                    value={vertexJson}
                    onChange={(e) => setVertexJson(e.target.value)}
                    placeholder={
                      s.vertex_json_saved
                        ? `Guardado: ${s.vertex_client_email || "cuenta de servicio configurada"} — pega aquí un nuevo JSON para reemplazarlo`
                        : '{"type": "service_account", "project_id": "...", "private_key": "...", "client_email": "..."}'
                    }
                    data-testid="settings-vertex_service_account_json-input"
                    className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-xs transition-colors font-mono resize-y bg-white"
                  />
                  <p className="text-[10px] text-slate-400 mt-1">
                    Pega el contenido COMPLETO del archivo .json descargado de Google Cloud (IAM → Cuentas de servicio → Claves → Crear clave JSON). La cuenta necesita el rol "Usuario de Vertex AI" y la API de Vertex AI habilitada en el proyecto.
                  </p>
                </div>
                <Input label="Project ID de Google Cloud" field="vertex_project" value={s.vertex_project} onChange={set} placeholder="mi-proyecto-123456" hint="Se autocompleta desde el JSON si lo dejas vacío" />
                <Input label="Región de Vertex AI" field="vertex_location" value={s.vertex_location} onChange={set} placeholder="us-central1" hint="Ej.: us-central1, southamerica-east1" />
              </>
            )}
            <Input label="Modelo de consultoría (chat de casos)" field="ai_model" value={s.ai_model} onChange={set} options={MODELS} placeholder="gemini-4-neon" hint="Responde al cliente en los casos. Elige de la lista o escribe otro. Si lo cambias, actualiza abajo las tarifas de tokens: de ellas depende cuántos créditos gasta cada respuesta." />
            <Input label="Modelo de lectura rápida de contexto" field="memory_model" value={s.memory_model} onChange={set} options={MODELS} placeholder="gemini-3.1-flash-lite" hint="Tarea simple y barata: mantiene la ficha del caso, resume cada archivo al subirlo, elige qué archivos releer y clasifica documentos de auditoría. Su costo lo asume la empresa." />
            <Input label="Modelo de auditorías" field="audit_model" value={s.audit_model} onChange={set} options={MODELS} placeholder="gemini-4-carbon" hint="Redacta el informe de auditoría de condominios." />
            <Input label="Modelo de imágenes (Imagen IA de los casos)" field="image_model" value={s.image_model} onChange={set} options={IMAGE_MODELS} placeholder="gemini-3.1-flash-image-preview" hint="Crea los diagramas e ilustraciones del botón «Imagen IA». Debe ser un modelo de Gemini que genere imágenes; los modelos de texto no sirven. Vacío = gemini-3.1-flash-image-preview." />
            <Input label="Créditos por imagen generada" field="image_credits" value={s.image_credits} onChange={set} placeholder="13" hint={imageHint(s)} />
            <Input label="Email de contacto" field="contact_email" value={s.contact_email} onChange={set} />
            <Input label="Auditoría: monto referencial plan pequeño (S/)" field="price_small" value={s.price_small} onChange={set} hint="Solo pre-llena el generador de documentos. No se muestra en la web." />
            <Input label="Auditoría: monto referencial plan mediano-grande (S/)" field="price_medium" value={s.price_medium} onChange={set} hint="Solo pre-llena el generador de documentos. No se muestra en la web." />
            <Input label="Precio por chat (US$)" field="price_chat_usd" value={s.price_chat_usd} onChange={set} hint="Asesoría legal y contable: precio de cada chat habilitado" />
            <Input label="Créditos incluidos por chat" field="chat_credits" value={s.chat_credits} onChange={set} hint="Sugerido: 1200. Costo máximo de IA = créditos × costo por crédito" />
            <Input label="Precio paquete adicional (US$)" field="price_extra_usd" value={s.price_extra_usd} onChange={set} />
            <Input label="Créditos del paquete adicional" field="extra_credits" value={s.extra_credits} onChange={set} hint="Sugerido: 600" />
            <Input label="Créditos de prueba gratis" field="trial_credits" value={s.trial_credits} onChange={set} hint="Una sola vez por cuenta, en su primer chat. 0 = sin prueba. Sugerido: 50" />
            <Input label="Costo de IA por crédito (US$)" field="credit_usd" value={s.credit_usd} onChange={set} hint="Cada crédito cubre este costo real de IA. Con 0.004 y 1200 créditos, el costo máximo de IA por chat es US$ 4.80 (30% del precio). Cambiarlo no altera los créditos ya entregados." />
            <Input label="Precio de la IA: tokens leídos (US$ por millón)" field="ai_price_in_usd" value={s.ai_price_in_usd} onChange={set} hint="Tarifa de entrada del modelo de consultoría. Revísala en la página de precios de Google cuando cambies de modelo. gemini-4-neon: 3 · gemini-3.1-pro-preview: 2" />
            <Input label="Precio de la IA: tokens escritos (US$ por millón)" field="ai_price_out_usd" value={s.ai_price_out_usd} onChange={set} hint="Tarifa de salida, incluye el razonamiento del modelo. gemini-4-neon: 15 · gemini-3.1-pro-preview: 12" />
            <Input label="Precio por búsqueda de Google (US$)" field="ai_search_usd" value={s.ai_search_usd} onChange={set} hint="Google cobra US$ 14 por cada 1000 búsquedas (0.014). Solo se puede contar con API key de Google o Vertex; con la Universal Key de Emergent no se registra." />
            <Input label="Espacio de archivos en prueba gratis (MB)" field="upload_cap_trial_mb" value={s.upload_cap_trial_mb} onChange={set} hint="Total por caso entre chat, hechos y pagos. Sugerido: 25" />
            <Input label="Espacio de archivos en chat pagado (MB)" field="upload_cap_paid_mb" value={s.upload_cap_paid_mb} onChange={set} hint="Total por caso (cada archivo sigue limitado a 50 MB). Sugerido: 500" />
            <Input label="Cuenta bancaria en soles" field="bank_account_pen" value={s.bank_account_pen} onChange={set} hint="Se muestra al cliente que paga por depósito o transferencia" />
            <Input label="Cuenta bancaria en dólares" field="bank_account_usd" value={s.bank_account_usd} onChange={set} />
          </div>
        </div>

        <div className="bg-white border border-slate-200 p-6" data-testid="settings-whatsapp-card">
          <div className="flex items-center gap-3">
            <MessageCircle className="text-[#0284C7]" size={22} strokeWidth={1.5} />
            <h3 className="font-heading font-bold text-[#0F172A]">Botón flotante de WhatsApp</h3>
          </div>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            Aparece en las páginas públicas. El visitante elige el servicio que le interesa y se abre el chat con el
            mensaje ya escrito.
          </p>
          <div className="mt-5 grid sm:grid-cols-2 gap-4">
            <label className="sm:col-span-2 flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={!!s.whatsapp_enabled}
                onChange={(e) => set("whatsapp_enabled", e.target.checked)}
                data-testid="settings-whatsapp_enabled-checkbox"
              />
              Mostrar el botón de WhatsApp en la web
            </label>
            <Input label="Número de WhatsApp" field="whatsapp_number" value={s.whatsapp_number} onChange={set} placeholder="51999888777" hint="Con código de país, solo dígitos. Ej.: 51 + número" />
            <Input label="Mensaje inicial" field="whatsapp_message" value={s.whatsapp_message} onChange={set} hint="Usa {servicio} donde debe ir el servicio elegido" />
          </div>
        </div>

        <div className="bg-white border border-slate-200 p-6" data-testid="settings-assistant-card">
          <div className="flex items-center gap-3">
            <Bot className="text-[#0284C7]" size={22} strokeWidth={1.5} />
            <h3 className="font-heading font-bold text-[#0F172A]">Chat de atención al cliente (IA)</h3>
          </div>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            Chat flotante de las páginas públicas. Responde solo sobre OnBuySolutions, Gusto Peruano, Hoteles QR y
            Tienda Fácil QR. Usa el proveedor de IA activo de arriba, pero con su propio modelo económico.
          </p>
          <div className="mt-5 grid sm:grid-cols-2 gap-4">
            <label className="sm:col-span-2 flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={!!s.assistant_enabled}
                onChange={(e) => set("assistant_enabled", e.target.checked)}
                data-testid="settings-assistant_enabled-checkbox"
              />
              Mostrar el chat en la web
            </label>
            <Input label="Modelo del chat" field="assistant_model" value={s.assistant_model} onChange={set} placeholder="gemini-2.5-flash" hint="Modelo económico y rápido. Vacío = gemini-2.5-flash. Con API Key propia de Google también puedes usar gemini-2.5-flash-lite (aún más barato); la Universal Key de Emergent no lo admite." />
            <Input label="Máximo de mensajes por día" field="assistant_daily_limit" value={s.assistant_daily_limit} onChange={set} hint="Tope total de consultas diarias entre todos los visitantes, para controlar el gasto" />
            <div className="sm:col-span-2">
              <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Información adicional para el asistente</label>
              <textarea
                rows={5}
                maxLength={4000}
                value={s.assistant_extra_info ?? ""}
                onChange={(e) => set("assistant_extra_info", e.target.value)}
                placeholder="Ej.: precios de planes de Gusto Peruano y Hoteles QR, horarios de atención, promociones vigentes…"
                data-testid="settings-assistant_extra_info-input"
                className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors resize-y bg-white"
              />
              <p className="text-[10px] text-slate-400 mt-1">
                El asistente ya conoce los servicios y los precios de la asesoría legal. Agrega aquí datos que cambien seguido.
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white border border-slate-200 p-6">
          <div className="flex items-center gap-3">
            <KeyRound className="text-[#0284C7]" size={22} strokeWidth={1.5} />
            <h3 className="font-heading font-bold text-[#0F172A]">Email y Libro de Reclamaciones (Resend)</h3>
          </div>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            Se usa para enviar la constancia de la hoja de reclamación al consumidor y la notificación de
            nuevos reclamos a tu correo. Con dominio verificado en Resend, cambia el remitente a tu dominio.
          </p>
          <div className="mt-5 grid sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2">
              <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">API Key de Resend</label>
              <input
                type="text"
                value={resendKey}
                onChange={(e) => setResendKey(e.target.value)}
                placeholder={s.resend_key_masked ? `Actual: ${s.resend_key_masked} — escribe aquí para reemplazarla` : "re_…"}
                data-testid="settings-resend_api_key-input"
                className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors font-mono"
              />
              <p className="text-[10px] text-slate-400 mt-1">Déjalo vacío para mantener la clave actual.</p>
            </div>
            <Input label="Remitente (from)" field="resend_sender" value={s.resend_sender} onChange={set} hint="Debe ser de un dominio verificado en Resend. En modo prueba: onboarding@resend.dev" />
            <Input label="Email de notificación de reclamos" field="complaints_notify_email" value={s.complaints_notify_email} onChange={set} hint="Aquí recibirás cada nuevo reclamo o queja" />
          </div>
        </div>

        <div className="bg-white border border-slate-200 p-6" data-testid="settings-mail-card">
          <div className="flex items-center gap-3">
            <Mail className="text-[#0284C7]" size={22} strokeWidth={1.5} />
            <h3 className="font-heading font-bold text-[#0F172A]">Correos (bandeja del panel)</h3>
          </div>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            Usa la misma API Key de Resend de arriba (debe tener acceso completo, no solo de envío). Para recibir,
            crea en Resend un webhook con el evento <b>email.received</b> hacia esta dirección y pega aquí su clave de firma:
          </p>
          <code className="mt-2 block bg-slate-100 text-xs text-slate-700 px-3 py-2 break-all" data-testid="settings-webhook-url">
            {window.location.origin}/api/webhooks/resend
          </code>
          <div className="mt-5 grid gap-4">
            <Input label="Direcciones para enviar" field="mail_addresses" value={s.mail_addresses} onChange={set} placeholder="contacto@tudominio.com, ventas@tudominio.com" hint="Separadas por coma. Deben ser del dominio verificado en Resend. Si lo dejas vacío se usa el remitente de arriba." />
            <Input label="Reenviar copia a" field="forward_email" type="email" value={s.forward_email} onChange={set} placeholder="tucorreo@gmail.com" hint="Cada correo recibido y cada mensaje del formulario de contacto se reenvía aquí. Usa un correo externo (Gmail, Outlook), no uno de este dominio. Vacío = sin reenvío de correos." />
            <div>
              <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Clave de firma del webhook</label>
              <input
                type="text"
                value={webhookSecret}
                onChange={(e) => setWebhookSecret(e.target.value)}
                placeholder={s.resend_webhook_secret_masked ? `Actual: ${s.resend_webhook_secret_masked} — escribe aquí para reemplazarla` : "whsec_…"}
                data-testid="settings-resend_webhook_secret-input"
                className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors font-mono"
              />
              <p className="text-[10px] text-slate-400 mt-1">Déjalo vacío para mantener la clave actual.</p>
            </div>
          </div>
        </div>

        <div className="bg-white border border-slate-200 p-6">
          <div className="flex items-center gap-3">
            <KeyRound className="text-[#0284C7]" size={22} strokeWidth={1.5} />
            <h3 className="font-heading font-bold text-[#0F172A]">Pagos con PayPal</h3>
          </div>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            Credenciales de tu app en developer.paypal.com. En modo <b>sandbox</b> los pagos son de prueba (sin
            dinero real); cambia a <b>live</b> con las credenciales de producción cuando estés listo para cobrar.
            El cobro se realiza en USD al tipo de cambio del día y la auditoría se activa automáticamente al pagar.
          </p>
          <div className="mt-5 grid sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2">
              <Input label="Client ID de PayPal" field="paypal_client_id" value={s.paypal_client_id} onChange={set} placeholder="Ae68…" />
            </div>
            <div className="sm:col-span-2">
              <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Secret Key de PayPal</label>
              <input
                type="text"
                value={paypalSecret}
                onChange={(e) => setPaypalSecret(e.target.value)}
                placeholder={s.paypal_secret_masked ? `Actual: ${s.paypal_secret_masked} — escribe aquí para reemplazarla` : "EEY5…"}
                data-testid="settings-paypal_secret-input"
                className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors font-mono"
              />
              <p className="text-[10px] text-slate-400 mt-1">Déjalo vacío para mantener la clave actual.</p>
            </div>
            <div>
              <label className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Modo</label>
              <select
                value={s.paypal_mode || "sandbox"}
                onChange={(e) => set("paypal_mode", e.target.value)}
                data-testid="settings-paypal_mode-select"
                className="mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white"
              >
                <option value="sandbox">Sandbox (pruebas)</option>
                <option value="live">Live (producción)</option>
              </select>
            </div>
          </div>
        </div>

        <div className="bg-white border border-slate-200 p-6">
          <div className="flex items-center gap-3">
            <Building2 className="text-[#0284C7]" size={22} strokeWidth={1.5} />
            <h3 className="font-heading font-bold text-[#0F172A]">Datos de OnBuySolutions S.A.C.</h3>
          </div>
          <p className="text-xs text-slate-500 mt-2 leading-relaxed">
            Se usan para pre-llenar automáticamente el generador de documentos (contratos, propuestas, recibos).
          </p>
          <div className="mt-5 grid sm:grid-cols-2 gap-4">
            <Input label="Razón social" field="empresa_razon_social" value={s.empresa_razon_social} onChange={set} />
            <Input label="RUC" field="empresa_ruc" value={s.empresa_ruc} onChange={set} placeholder="20XXXXXXXXX" />
            <Input label="Representante legal" field="empresa_representante" value={s.empresa_representante} onChange={set} />
            <Input label="DNI del representante" field="empresa_dni" value={s.empresa_dni} onChange={set} />
            <Input label="Dirección fiscal" field="empresa_direccion" value={s.empresa_direccion} onChange={set} />
            <Input label="Ciudad" field="empresa_ciudad" value={s.empresa_ciudad} onChange={set} />
          </div>
        </div>

        <BackupPanel />

        <button
          onClick={save}
          disabled={saving}
          data-testid="settings-save-btn"
          className="inline-flex items-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold px-8 py-3.5 rounded-full text-sm transition-colors"
        >
          <Save size={16} />
          {saving ? "Guardando…" : "Guardar configuración"}
        </button>
      </div>
    </div>
  );
};
