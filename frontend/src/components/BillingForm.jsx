const inputCls = "w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2 text-sm transition-colors";
const labelCls = "block text-[11px] font-semibold text-slate-600 mb-1";

export const billingErrors = (b) => {
  const e = {};
  if ((b.full_name || "").trim().length < 3) e.full_name = "Escribe tus nombres y apellidos";
  if (!/^\d{8}$/.test(b.dni || "")) e.dni = "El DNI tiene 8 dígitos";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test((b.email || "").trim())) e.email = "Correo no válido";
  if (b.doc_type === "factura") {
    if (!/^\d{11}$/.test(b.ruc || "")) e.ruc = "El RUC tiene 11 dígitos";
    if ((b.business_name || "").trim().length < 3) e.business_name = "Escribe la razón social";
  }
  return e;
};

export const cleanBilling = (b) => ({
  full_name: b.full_name.trim(),
  dni: b.dni,
  email: b.email.trim(),
  doc_type: b.doc_type,
  ruc: b.doc_type === "factura" ? b.ruc : null,
  business_name: b.doc_type === "factura" ? b.business_name.trim() : null,
});

export const billingLines = (b) => [
  ["Nombres y apellidos", b.full_name],
  ["DNI", b.dni],
  ["Correo", b.email],
  ["Comprobante", b.doc_type === "factura" ? "Factura" : "Boleta"],
  ...(b.doc_type === "factura" ? [["RUC", b.ruc], ["Razón social", b.business_name]] : []),
];

export const BillingSummary = ({ billing }) => (
  <dl className="text-[11px] text-slate-600 leading-relaxed">
    {billingLines(billing).map(([k, v]) => (
      <div key={k} className="break-words">
        <dt className="inline text-slate-400">{k}: </dt>
        <dd className="inline font-medium">{v}</dd>
      </div>
    ))}
  </dl>
);

const Field = ({ id, label, error, ...props }) => (
  <div className="min-w-0">
    <label htmlFor={`billing-${id}`} className={labelCls}>{label}</label>
    <input id={`billing-${id}`} data-testid={`billing-${id}`} className={`${inputCls} ${error ? "border-red-400" : ""}`} {...props} />
    {error && <p className="text-[11px] text-red-600 mt-1" data-testid={`billing-${id}-error`}>{error}</p>}
  </div>
);

export const BillingForm = ({ value, onChange, showErrors }) => {
  const errors = showErrors ? billingErrors(value) : {};
  const set = (key) => (e) => onChange({ ...value, [key]: e.target.value });
  const digits = (key, max) => (e) => onChange({ ...value, [key]: e.target.value.replace(/\D/g, "").slice(0, max) });
  return (
    <div className="border border-slate-200 p-4 space-y-3" data-testid="billing-form">
      <p className="text-xs font-semibold text-[#0F172A]">Datos para tu boleta o factura</p>
      <Field id="full-name" label="Nombres y apellidos" value={value.full_name || ""} onChange={set("full_name")} error={errors.full_name} autoComplete="name" maxLength={120} />
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <Field id="dni" label="Número de DNI" value={value.dni || ""} onChange={digits("dni", 8)} error={errors.dni} inputMode="numeric" />
        <Field id="email" label="Correo electrónico" type="email" value={value.email || ""} onChange={set("email")} error={errors.email} autoComplete="email" />
      </div>
      <div>
        <p className={labelCls}>Comprobante</p>
        <div className="grid grid-cols-2 gap-3" role="radiogroup">
          {[["boleta", "Boleta"], ["factura", "Factura"]].map(([key, text]) => (
            <button
              key={key}
              type="button"
              role="radio"
              aria-checked={value.doc_type === key}
              onClick={() => onChange({ ...value, doc_type: key })}
              data-testid={`billing-doc-${key}`}
              className={`p-2.5 border text-xs font-semibold transition-colors ${value.doc_type === key ? "border-[#0284C7] bg-sky-50 text-[#0284C7]" : "border-slate-200 text-slate-600 hover:border-slate-300"}`}
            >
              {text}
            </button>
          ))}
        </div>
      </div>
      {value.doc_type === "factura" && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3" data-testid="billing-invoice-fields">
          <Field id="ruc" label="Número de RUC" value={value.ruc || ""} onChange={digits("ruc", 11)} error={errors.ruc} inputMode="numeric" />
          <Field id="business-name" label="Razón social" value={value.business_name || ""} onChange={set("business_name")} error={errors.business_name} maxLength={160} />
        </div>
      )}
    </div>
  );
};
