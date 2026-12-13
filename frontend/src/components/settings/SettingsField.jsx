import { CheckCircle2, CircleAlert } from "lucide-react";
import { Switch } from "@/components/ui/switch";

const labelCls = "text-[11px] tracking-[0.12em] uppercase text-slate-500 font-semibold";
const inputCls = "mt-1.5 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white rounded-md";

const SecretStatus = ({ field, saved }) => {
  if (saved)
    return <span data-testid={`settings-${field.f}-status`} className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-full normal-case tracking-normal"><CheckCircle2 size={11} /> Configurada · {saved}</span>;
  if (field.optional) return <span data-testid={`settings-${field.f}-status`} className="text-[11px] font-semibold text-slate-500 bg-slate-100 border border-slate-200 px-2 py-0.5 rounded-full normal-case tracking-normal">Opcional</span>;
  return <span data-testid={`settings-${field.f}-status`} className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-700 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded-full normal-case tracking-normal"><CircleAlert size={11} /> Falta</span>;
};

export const SettingsField = ({ field, s, secrets, onChange, onSecret }) => {
  if (field.heading)
    return (
      <div className="sm:col-span-2 pt-4 first:pt-0 border-t first:border-t-0 border-slate-100">
        <h4 className="font-heading font-bold text-sm text-[#0F172A]">{field.heading}</h4>
        {field.note && <p className="text-xs text-slate-500 mt-1 leading-relaxed">{field.note}</p>}
      </div>
    );
  if (field.code) return <code data-testid={field.testId} className="sm:col-span-2 block bg-slate-100 text-xs text-slate-700 px-3 py-2 break-all rounded-md">{field.code()}</code>;

  const f = field.f;
  const hint = typeof field.hint === "function" ? field.hint(s) : field.hint;
  const wrap = field.wide || field.type === "textarea" ? "sm:col-span-2" : "";

  if (field.type === "switch")
    return (
      <label className={`${wrap} flex items-center justify-between gap-4 border border-slate-200 rounded-md px-4 py-3 cursor-pointer`}>
        <span className="text-sm font-medium text-[#0F172A]">{field.label}</span>
        <Switch checked={!!s[f]} onCheckedChange={(v) => onChange(f, v)} data-testid={`settings-${f}-checkbox`} />
      </label>
    );

  const secret = field.type === "secret";
  const saved = secret ? field.saved(s) : null;
  const common = {
    value: secret ? secrets[f] || "" : s[f] ?? "",
    onChange: (e) => (secret ? onSecret : onChange)(f, e.target.value),
    placeholder: secret && saved ? "Escribe aquí solo para reemplazarla" : field.ph || field.label,
    "data-testid": `settings-${f}-${field.type === "select" ? "select" : "input"}`,
    className: `${inputCls} ${secret ? "font-mono" : ""}`,
  };
  return (
    <div className={`${wrap} min-w-0`}>
      <label className={`${labelCls} flex flex-wrap items-center gap-2`}>
        {field.label}
        {secret && <SecretStatus field={field} saved={saved} />}
      </label>
      {field.type === "select" ? (
        <select {...common} value={s[f] || field.def}>{field.choices.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
      ) : field.rows ? (
        <textarea rows={field.rows} maxLength={field.maxLength} {...common} className={`${common.className} resize-y ${secret ? "text-xs" : ""}`} />
      ) : (
        <>
          <input type={field.type === "email" ? "email" : "text"} inputMode={field.num ? "decimal" : undefined} autoComplete="off" list={field.options ? `options-${f}` : undefined} {...common} />
          {field.options && <datalist id={`options-${f}`}>{field.options.map((o) => <option key={o} value={o} />)}</datalist>}
        </>
      )}
      {hint && <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed">{hint}</p>}
    </div>
  );
};
