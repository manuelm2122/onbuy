import { useCallback, useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { ClipboardList, FileText, Upload, FileCheck2, CheckCircle2, Loader2, AlertTriangle, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { AuditPortal } from "@/components/audits/portal/AuditPortal";

const EMPTY = {
  full_name: "", dni: "", position: "", phone: "", email: "", company_name: "", company_ruc: "", company_address: "",
  district: "", units: "", period: "", purpose: "", docs_available: "", billing_doc: "boleta", client_message: "",
};
const STEPS = [
  [ClipboardList, "Nos cuentas tu caso", "Completas este formulario con los datos del condominio o empresa. Toma unos 3 minutos."],
  [FileText, "Recibes tu cotización", "Con esos datos preparamos una cotización a medida, con precio en soles, plazo y forma de pago."],
  [Upload, "Nos envías los documentos", "Si aceptas, te pediremos los estados de cuenta, recibos y demás documentos del periodo."],
  [FileCheck2, "Te entregamos el informe", "Revisamos y cruzamos toda la documentación y te entregamos el informe de auditoría."],
];
const label = "block text-xs font-semibold text-slate-600 mb-1";
const input = "w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white";

const validate = (f) => {
  const e = {};
  if (f.full_name.trim().length < 3) e.full_name = "Escribe tus nombres y apellidos";
  if (!/^\d{8}$/.test(f.dni)) e.dni = "El DNI tiene 8 dígitos";
  if (f.phone.trim().length < 6) e.phone = "Escribe un teléfono de contacto";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email.trim())) e.email = "Correo no válido";
  if (f.company_name.trim().length < 2) e.company_name = "Indica el nombre del condominio o empresa";
  if (f.company_ruc && !/^\d{11}$/.test(f.company_ruc)) e.company_ruc = "El RUC tiene 11 dígitos";
  if (!(Number(f.units) >= 1)) e.units = "Indica el número de unidades";
  if (f.period.trim().length < 2) e.period = "Indica el periodo a auditar";
  return e;
};

const Field = ({ id, text, error, area, ...props }) => {
  const Tag = area ? "textarea" : "input";
  return (
    <div className="min-w-0">
      <label htmlFor={`intake-${id}`} className={label}>{text}</label>
      <Tag id={`intake-${id}`} data-testid={`intake-${id}`} className={`${input} ${area ? "resize-y" : ""} ${error ? "border-red-400" : ""}`} {...props} />
      {error && <p className="text-[11px] text-red-600 mt-1" data-testid={`intake-${id}-error`}>{error}</p>}
    </div>
  );
};

const Shell = ({ children }) => (
  <div className="min-h-screen bg-[#F8FAFC]">
    <header className="bg-[#0F172A] text-white">
      <div className="max-w-3xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between gap-3">
        <Link to="/" className="font-heading font-black tracking-tight" data-testid="intake-logo-link">OnBuySolutions</Link>
        <span className="text-[11px] text-slate-300 flex items-center gap-1.5"><ShieldCheck size={13} /> Enlace privado</span>
      </div>
    </header>
    <main className="max-w-3xl mx-auto px-4 sm:px-6 py-8 sm:py-12">{children}</main>
  </div>
);

const Notice = ({ icon: Icon, tone, title, text, testid }) => (
  <div className="bg-white border border-slate-200 p-8 sm:p-12 text-center" data-testid={testid}>
    <Icon className={`mx-auto ${tone}`} size={44} strokeWidth={1.4} />
    <h1 className="font-heading font-bold text-2xl text-[#0F172A] mt-5">{title}</h1>
    <p className="text-sm text-slate-600 mt-3 max-w-md mx-auto leading-relaxed">{text}</p>
  </div>
);

export default function AuditIntake() {
  const { token } = useParams();
  const [state, setState] = useState("loading");
  const [error, setError] = useState("");
  const [form, setForm] = useState(EMPTY);
  const [showErrors, setShowErrors] = useState(false);
  const [sending, setSending] = useState(false);
  const [portal, setPortal] = useState(null);

  const load = useCallback(() => {
    const base = `/public/audit-intake/${token}`;
    return Promise.all([api.get(base), api.get(`${base}/portal`)])
      .then(([{ data }, { data: p }]) => {
        if (p.portal) {
          setPortal(p.portal);
          return setState("portal");
        }
        if (data.submitted) return setState("done");
        const prefill = Object.fromEntries(Object.entries(data.prefill).filter(([, v]) => v));
        setForm((f) => ({ ...f, ...prefill, billing_doc: prefill.billing_doc || "boleta" }));
        setState("form");
      })
      .catch((err) => {
        setError(formatApiErrorDetail(err.response?.data?.detail) || "No se pudo abrir el enlace.");
        setState("invalid");
      });
  }, [token]);
  useEffect(() => { load(); }, [load]);

  const errors = showErrors ? validate(form) : {};
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const digits = (k, max) => (e) => setForm({ ...form, [k]: e.target.value.replace(/\D/g, "").slice(0, max) });

  const submit = async (e) => {
    e.preventDefault();
    if (Object.keys(validate(form)).length) {
      setShowErrors(true);
      toast.error("Revisa los campos marcados");
      return;
    }
    setSending(true);
    try {
      await api.post(`/public/audit-intake/${token}`, { ...form, units: Number(form.units), email: form.email.trim() });
      await load();
      window.scrollTo({ top: 0 });
    } catch (err) {
      if (err.response?.status === 409) load();
      else toast.error(formatApiErrorDetail(err.response?.data?.detail) || "No se pudieron enviar los datos");
    } finally {
      setSending(false);
    }
  };

  if (state === "loading") return <Shell><div className="py-24 flex justify-center" data-testid="intake-loading"><Loader2 className="animate-spin text-[#0284C7]" size={26} /></div></Shell>;
  if (state === "invalid") return <Shell><Notice icon={AlertTriangle} tone="text-amber-500" title="Enlace no disponible" text={error} testid="intake-invalid" /></Shell>;
  if (state === "portal") return <Shell><AuditPortal token={token} portal={portal} onPortal={setPortal} /></Shell>;
  if (state === "done")
    return (
      <Shell>
        <Notice icon={CheckCircle2} tone="text-emerald-500" title="¡Recibimos tus datos!" testid="intake-done"
          text="Gracias. Con esta información prepararemos tu cotización y te la enviaremos por WhatsApp o correo. Guarda este enlace: lo usaremos también en los siguientes pasos." />
      </Shell>
    );

  return (
    <Shell>
      <section data-testid="intake-welcome">
        <p className="text-[11px] tracking-[0.2em] uppercase text-[#0284C7] font-semibold">Auditoría de condominios y empresas</p>
        <h1 className="font-heading font-black text-3xl sm:text-4xl text-[#0F172A] mt-2">Bienvenido. Empecemos por tu cotización.</h1>
        <p className="text-sm sm:text-base text-slate-600 mt-3 leading-relaxed">
          Revisamos las cuentas de tu condominio o empresa y te entregamos un informe claro con los hallazgos. Así funciona:
        </p>
        <ol className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-3">
          {STEPS.map(([Icon, title, text], i) => (
            <li key={title} className="bg-white border border-slate-200 p-4 flex gap-3" data-testid={`intake-step-${i + 1}`}>
              <span className="shrink-0 w-9 h-9 rounded-full bg-sky-50 text-[#0284C7] flex items-center justify-center"><Icon size={17} /></span>
              <div className="min-w-0">
                <p className="text-sm font-semibold text-[#0F172A]">{i + 1}. {title}</p>
                <p className="text-xs text-slate-500 mt-1 leading-relaxed">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <form onSubmit={submit} noValidate className="mt-8 bg-white border border-slate-200 p-4 sm:p-8 space-y-6" data-testid="intake-form">
        <div>
          <h2 className="font-heading font-bold text-[#0F172A] text-lg">Tus datos de contacto</h2>
          <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field id="full-name" text="Nombres y apellidos *" value={form.full_name} onChange={set("full_name")} error={errors.full_name} autoComplete="name" maxLength={120} />
            <Field id="dni" text="Número de DNI *" value={form.dni} onChange={digits("dni", 8)} error={errors.dni} inputMode="numeric" />
            <Field id="phone" text="Teléfono o WhatsApp *" value={form.phone} onChange={set("phone")} error={errors.phone} inputMode="tel" maxLength={20} />
            <Field id="email" text="Correo electrónico *" type="email" value={form.email} onChange={set("email")} error={errors.email} autoComplete="email" />
            <Field id="position" text="Tu cargo (ej. presidente de la junta)" value={form.position} onChange={set("position")} maxLength={80} />
          </div>
        </div>
        <div>
          <h2 className="font-heading font-bold text-[#0F172A] text-lg">Condominio o empresa a auditar</h2>
          <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field id="company-name" text="Nombre del condominio o empresa *" value={form.company_name} onChange={set("company_name")} error={errors.company_name} maxLength={160} />
            <Field id="company-ruc" text="RUC (si tiene)" value={form.company_ruc} onChange={digits("company_ruc", 11)} error={errors.company_ruc} inputMode="numeric" />
            <Field id="company-address" text="Dirección" value={form.company_address} onChange={set("company_address")} maxLength={200} />
            <Field id="district" text="Distrito" value={form.district} onChange={set("district")} maxLength={80} />
            <Field id="units" text="Número de unidades (departamentos, casas o locales) *" value={form.units} onChange={digits("units", 4)} error={errors.units} inputMode="numeric" />
            <Field id="period" text="Periodo a auditar * (ej. enero a diciembre 2025)" value={form.period} onChange={set("period")} error={errors.period} maxLength={80} />
          </div>
          <div className="mt-4 grid grid-cols-1 gap-4">
            <Field id="purpose" area rows={3} text="¿Por qué necesitas la auditoría?" value={form.purpose} onChange={set("purpose")} maxLength={1000} placeholder="Ej. cambio de junta directiva, dudas sobre gastos, rendición de cuentas…" />
            <Field id="docs-available" area rows={3} text="¿Qué documentación tienes disponible?" value={form.docs_available} onChange={set("docs_available")} maxLength={1000} placeholder="Ej. estados de cuenta bancarios, recibos de mantenimiento, facturas, actas, planillas…" />
          </div>
        </div>
        <div>
          <h2 className="font-heading font-bold text-[#0F172A] text-lg">Comprobante de pago</h2>
          <div className="mt-4 grid grid-cols-2 gap-3 max-w-sm" role="radiogroup">
            {[["boleta", "Boleta"], ["factura", "Factura"]].map(([k, text]) => (
              <button key={k} type="button" role="radio" aria-checked={form.billing_doc === k} onClick={() => setForm({ ...form, billing_doc: k })} data-testid={`intake-doc-${k}`}
                className={`p-3 border text-sm font-semibold transition-colors ${form.billing_doc === k ? "border-[#0284C7] bg-sky-50 text-[#0284C7]" : "border-slate-200 text-slate-600 hover:border-slate-300"}`}>
                {text}
              </button>
            ))}
          </div>
          {form.billing_doc === "factura" && !form.company_ruc && <p className="text-xs text-amber-700 mt-2" data-testid="intake-ruc-hint">Para emitir factura necesitaremos el RUC; puedes escribirlo arriba.</p>}
          <div className="mt-4">
            <Field id="client-message" area rows={2} text="¿Algo más que debamos saber? (opcional)" value={form.client_message} onChange={set("client_message")} maxLength={1000} />
          </div>
        </div>
        <button type="submit" disabled={sending} data-testid="intake-submit-btn" className="w-full sm:w-auto inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold px-10 py-3.5 rounded-full text-sm transition-colors">
          {sending && <Loader2 size={16} className="animate-spin" />} Enviar datos y solicitar cotización
        </button>
        <p className="text-[11px] text-slate-400 leading-relaxed">
          Usaremos estos datos solo para preparar tu cotización y prestarte el servicio. Consulta nuestra <Link to="/privacidad" className="underline hover:text-[#0284C7]">política de privacidad</Link>.
        </p>
      </form>
    </Shell>
  );
}
