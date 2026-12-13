import { useState } from "react";
import { AlertTriangle, BookOpenText, Calculator, CalendarClock, Check, Compass, FileSignature, ImagePlus, ListChecks, Loader2, Pencil, Route, Sparkles, Undo2, Wallet, X } from "lucide-react";

const fmt = (d) => (d || "").split("-").reverse().join("/");
const INPUT_LABELS = {
  fecha_ingreso: "Fecha de ingreso", fecha_cese: "Fecha de cese", sueldo: "Remuneración mensual", asignacion_familiar: "Asignación familiar",
  vacaciones_pendientes_dias: "Días de vacaciones no gozadas", despido_arbitrario: "Indemnización por despido arbitrario", rmv: "Remuneración mínima",
  capital: "Capital adeudado", fecha_inicio: "Desde", fecha_fin: "Hasta", tipo: "Tipo de interés", tasa_anual: "Tasa anual (%)",
  factor_inicio: "Factor SBS inicial", factor_fin: "Factor SBS final", monto_mensual: "Pensión mensual", mes_inicio: "Primer mes",
  mes_fin: "Último mes", pagos: "Pagos realizados", renta_mensual: "Renta mensual", moneda: "Moneda", penalidad_mensual: "Penalidad mensual", garantia: "Garantía",
  dias: "Días del plazo", feriados_extra: "Días no laborables adicionales", cuantia: "Monto de la pretensión", cedulas: "Cédulas de notificación",
  ofrecimiento_pruebas: "Demanda o contestación", apelacion_auto: "Apelación de auto", apelacion_sentencia: "Apelación de sentencia",
  indeterminable: "Cuantía indeterminable", urp: "URP", costo_cedula: "Costo por cédula",
};
const MONEY_INPUTS = ["sueldo", "rmv", "capital", "monto_mensual", "renta_mensual", "penalidad_mensual", "garantia", "cuantia", "urp", "costo_cedula"];
const TOOL = { hecho: ["facts", "Ver en la cronología"], plazo: ["timeline", "Ver en plazos"], pago: ["ledger", "Ver en pagos y deudas"], checklist: ["checklist", "Ver el checklist"], renombrar: ["uploads", "Ver los archivos"] };
const inputLabel = (k) => INPUT_LABELS[k] || k.replace(/_/g, " ");
const inputValue = (k, v, symbol) => {
  if (v === true) return "sí";
  if (v === false) return "no";
  if (MONEY_INPUTS.includes(k)) return `${symbol} ${money(v)}`;
  if (k === "moneda") return v === "USD" ? "dólares" : "soles";
  if (k === "tipo") return { laboral: "legal laboral", habiles: "días hábiles", calendario: "días calendario" }[v] || "legal efectiva";
  return /^\d{4}-\d{2}(-\d{2})?$/.test(String(v)) ? fmt(String(v)) : String(v).replace(/\n/g, ", ");
};
const money = (v) => Number(v).toLocaleString("es-PE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const btn = "inline-flex items-center gap-1 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors disabled:opacity-50";
const field = "w-full border border-slate-300 focus:border-[#0284C7] outline-none px-2.5 py-1.5 text-xs bg-white text-slate-800 transition-colors";

const KINDS = {
  hecho: { icon: BookOpenText, label: () => "Hecho para la cronología", fields: [["date", "Fecha", "date"], ["text", "Hecho", "area"]] },
  plazo: { icon: CalendarClock, label: (d) => (d.tipo === "etapa" ? "Etapa del caso" : "Plazo"), fields: [["title", "Título", "text"], ["date", "Fecha", "date"], ["note", "Nota", "area"]] },
  pago: { icon: Wallet, label: (d) => (d.tipo === "cargo" ? "Deuda (cargo)" : "Pago recibido o realizado"), fields: [["date", "Fecha", "date"], ["amount", "Monto", "number"], ["concept", "Concepto", "text"], ["repeat_until", "Repetir cada mes hasta (opcional)", "month"]] },
  renombrar: { icon: FileSignature, label: () => "Nombre de archivo", fields: [["new_name", "Nombre nuevo", "text"]] },
  checklist: { icon: ListChecks, label: () => "Checklist de requisitos", fields: [] },
  calculo: { icon: Calculator, label: () => "Cálculo por fórmula", fields: [] },
  aviso: { icon: AlertTriangle, label: () => "Aviso del agente", fields: [] },
  ruta: { icon: Route, label: () => "Ruta del caso", fields: [] },
  imagen: { icon: ImagePlus, label: () => "Imagen sugerida por el agente", fields: [["title", "Título", "text"], ["prompt", "Qué debe mostrar la imagen", "area"]] },
  tipo: { icon: Compass, label: () => "Tipo de caso", fields: [] },
};

const Body = ({ p, symbol }) => {
  const d = p.data;
  const proof = p.file_name && <span className="block text-[11px] text-slate-500 mt-0.5">Prueba: {p.file_name}</span>;
  if (p.kind === "hecho") return <><b>{fmt(d.date)}</b> · {d.text}{proof}</>;
  if (p.kind === "plazo") return <><b>{fmt(d.date)}</b> · {d.title}{d.note && <span className="block text-[11px] text-slate-500 mt-0.5">{d.note}</span>}</>;
  if (p.kind === "pago") return <><b>{fmt(d.date)}</b> · {d.concept} · <b>{symbol} {money(d.amount)}</b>{d.repeat_until && <> cada mes hasta {d.repeat_until.split("-").reverse().join("/")}</>}{proof}</>;
  if (p.kind === "renombrar") return <><span className="line-through text-slate-400 break-all">{d.old_name}</span> → <b className="break-all">{d.new_name}</b></>;
  if (p.kind === "checklist") return <>{d.label}{d.done.length > 0 && <span className="block text-[11px] text-slate-500 mt-0.5">Marca como cumplidos: {d.done.join("; ")}</span>}</>;
  if (p.kind === "calculo") return <>{d.title}<span className="block text-[11px] text-slate-500 mt-0.5">{Object.entries(d.inputs).map(([k, v]) => `${inputLabel(k)}: ${inputValue(k, v, d.inputs.moneda === "USD" ? "US$" : "S/")}`).join(" · ")}</span></>;
  if (p.kind === "imagen") return <><b>{d.title}</b>{p.status === "pendiente" && <span className="block text-[11px] text-slate-500 mt-0.5">{d.prompt}</span>}</>;
  if (p.kind === "ruta") return <>Tu caso avanzó a la etapa <b>{d.title}</b></>;
  if (p.kind === "tipo") return <>Tu caso es de tipo <b>{d.label}</b>: al aprobar verás la ruta del trámite</>;
  return d.text;
};

const Editor = ({ p, onSave, onCancel }) => {
  const isCalc = p.kind === "calculo";
  const fields = isCalc ? Object.keys(p.data.inputs).map((k) => [k, inputLabel(k), "text"]) : KINDS[p.kind].fields;
  const [form, setForm] = useState(() => (isCalc ? { ...p.data.inputs } : Object.fromEntries(fields.map(([k]) => [k, p.kind === "renombrar" ? p.data[k].replace(/\.[^.]+$/, "") : p.data[k]]))));
  const [saving, setSaving] = useState(false);
  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    if (await onSave(isCalc ? { inputs: form } : form)) onCancel();
    else setSaving(false);
  };
  return (
    <form onSubmit={save} className="mt-2 space-y-2" data-testid={`proposal-editor-${p.id}`}>
      {fields.map(([k, label, type]) => (
        <label key={k} className="block text-[10px] uppercase tracking-wider text-slate-500 font-semibold">
          {label}
          {type === "area"
            ? <textarea rows={3} value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} data-testid={`proposal-field-${k}-${p.id}`} className={`${field} mt-1 normal-case tracking-normal font-normal resize-y`} />
            : <input type={typeof form[k] === "boolean" ? "checkbox" : type} step="0.01" value={typeof form[k] === "boolean" ? undefined : form[k]} checked={typeof form[k] === "boolean" ? form[k] : undefined}
                onChange={(e) => setForm({ ...form, [k]: typeof form[k] === "boolean" ? e.target.checked : e.target.value })} data-testid={`proposal-field-${k}-${p.id}`}
                className={typeof form[k] === "boolean" ? "ml-2 align-middle accent-[#0284C7]" : `${field} mt-1 normal-case tracking-normal font-normal`} />}
        </label>
      ))}
      <div className="flex gap-2">
        <button type="submit" disabled={saving} data-testid={`proposal-save-${p.id}`} className={`${btn} bg-[#0284C7] hover:bg-[#0EA5E9] text-white`}>{saving && <Loader2 size={11} className="animate-spin" />} Guardar</button>
        <button type="button" onClick={onCancel} data-testid={`proposal-cancel-${p.id}`} className={`${btn} border border-slate-300 text-slate-500 hover:text-slate-800`}>Cancelar</button>
      </div>
    </form>
  );
};

const Card = ({ p, actions }) => {
  const meta = KINDS[p.kind];
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const run = async (fn) => {
    setBusy(true);
    await fn(p);
    setBusy(false);
  };
  const canEdit = meta.fields.length > 0 || p.kind === "calculo";
  const tool = TOOL[p.kind];
  if (p.status !== "pendiente")
    return (
      <div className={`border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-600 flex flex-wrap items-center gap-x-2 gap-y-0.5 ${p.status === "deshecha" ? "opacity-60" : ""}`} data-testid={`proposal-${p.id}`} data-kind={p.kind} data-status={p.status}>
        <meta.icon size={13} className="text-[#0284C7] shrink-0" />
        <span className="min-w-0 flex-1 basis-[calc(100%-1.75rem)] sm:basis-0 truncate [&_span]:!inline [&_span]:before:content-['_·_']" data-testid={`proposal-text-${p.id}`} title={meta.label(p.data)}><Body p={p} symbol={actions.symbol} /></span>
        <span className={`shrink-0 text-[11px] ${p.status === "aplicada" ? "text-emerald-700" : ""}`} data-testid={`proposal-state-${p.id}`}>
          {p.status === "aplicando" ? <span className="!inline-flex items-center gap-1 text-[#0284C7] before:!content-none"><Loader2 size={11} className="animate-spin" /> generando imagen…</span>
            : p.status === "deshecha" ? "deshecho" : p.kind === "imagen" ? "imagen generada" : p.auto ? "registrado solo" : "registrado"}
        </span>
        {p.status === "aplicada" && tool && (
          <button type="button" onClick={() => actions.openTool(tool[0])} data-testid={`proposal-open-${p.id}`} className="shrink-0 text-[11px] font-semibold text-[#0284C7] hover:underline">{tool[1]}</button>
        )}
        {p.status === "aplicada" && p.kind !== "imagen" && (
          <button type="button" disabled={busy} onClick={() => run(actions.undo)} data-testid={`proposal-undo-${p.id}`} title="Deshacer" className="shrink-0 inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500 hover:text-red-600 disabled:opacity-50 transition-colors"><Undo2 size={11} /> Deshacer</button>
        )}
      </div>
    );
  const tone = p.kind === "aviso" ? "border-amber-300 bg-amber-50" : p.status === "pendiente" ? "border-sky-300 bg-sky-50" : "border-slate-200 bg-white";
  return (
    <div className={`border ${tone} px-3.5 py-3 text-xs text-slate-700 ${p.status === "deshecha" ? "opacity-60" : ""}`} data-testid={`proposal-${p.id}`} data-kind={p.kind} data-status={p.status}>
      <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider font-semibold text-slate-500 flex-wrap">
        <meta.icon size={13} className={p.kind === "aviso" ? "text-amber-600" : "text-[#0284C7]"} /> {meta.label(p.data)}
        {p.status === "aplicada" && <span className="text-emerald-700 normal-case tracking-normal" data-testid={`proposal-state-${p.id}`}>· {p.auto ? "registrado automáticamente" : "registrado"}</span>}
        {p.status === "deshecha" && <span className="normal-case tracking-normal" data-testid={`proposal-state-${p.id}`}>· deshecho</span>}
      </p>
      {editing ? <Editor p={p} onSave={(data) => actions.edit(p, data)} onCancel={() => setEditing(false)} /> : (
        <>
          <p className="mt-1.5 leading-relaxed break-words" data-testid={`proposal-text-${p.id}`}><Body p={p} symbol={actions.symbol} /></p>
          {p.reason && p.status === "pendiente" && <p className="text-[11px] text-slate-400 mt-1">{p.reason}</p>}
          {p.kind === "imagen" && actions.image_credits && <p className="text-[11px] font-semibold text-amber-700 mt-1" data-testid={`proposal-image-cost-${p.id}`}>Generarla gasta {actions.image_credits} créditos de tu chat. Si la descartas no se gasta nada.</p>}
          <div className="mt-2 flex gap-1.5 flex-wrap">
            {p.status === "pendiente" && p.kind !== "aviso" && (
              <button type="button" disabled={busy} onClick={() => run(actions.approve)} data-testid={`proposal-approve-${p.id}`} className={`${btn} bg-[#0284C7] hover:bg-[#0EA5E9] text-white`}>{busy && p.kind === "imagen" ? <Loader2 size={12} className="animate-spin" /> : <Check size={12} />} {p.kind === "imagen" ? (busy ? "Generando imagen…" : "Generar imagen") : "Aprobar"}</button>
            )}
            {p.status === "pendiente" && canEdit && (
              <button type="button" onClick={() => setEditing(true)} data-testid={`proposal-edit-${p.id}`} className={`${btn} border border-slate-300 text-slate-600 hover:border-[#0284C7] hover:text-[#0284C7]`}><Pencil size={11} /> Editar</button>
            )}
            {p.status === "pendiente" && (
              <button type="button" disabled={busy} onClick={() => run(actions.dismiss)} data-testid={`proposal-dismiss-${p.id}`} className={`${btn} border border-slate-300 text-slate-500 hover:border-red-400 hover:text-red-600`}><X size={12} /> {p.kind === "aviso" ? "Entendido" : "Descartar"}</button>
            )}
            {p.status === "aplicada" && (
              <button type="button" disabled={busy} onClick={() => run(actions.undo)} data-testid={`proposal-undo-${p.id}`} className={`${btn} border border-slate-300 text-slate-500 hover:border-[#0284C7] hover:text-[#0284C7]`}><Undo2 size={11} /> Deshacer</button>
            )}
          </div>
        </>
      )}
    </div>
  );
};

export const ProposalCards = ({ items, actions, title }) => {
  if (!items.length) return null;
  return (
    <div className="w-full max-w-[94%] sm:max-w-[85%] mt-2 space-y-1.5" data-testid="proposal-group">
      <p className="text-[11px] font-semibold text-slate-500 flex items-center gap-1.5"><Sparkles size={12} className="text-[#0284C7]" /> {title || "Sugerencias del agente para tu expediente"}</p>
      {items.map((p) => <Card key={p.id} p={p} actions={actions} />)}
    </div>
  );
};

export const ProposalsBar = ({ proposals }) => {
  const [busy, setBusy] = useState(false);
  if (!proposals.working && proposals.pending < 2) return null;
  const all = async () => {
    setBusy(true);
    await proposals.approveAll();
    setBusy(false);
  };
  return (
    <div className="shrink-0 bg-sky-50 border-t border-sky-200 px-3 sm:px-5 py-1.5 sm:py-2 flex items-center justify-between gap-3 text-xs font-semibold text-[#0284C7]" data-testid="proposals-bar">
      <span className="flex items-center gap-1.5 min-w-0">
        {proposals.working ? <Loader2 size={13} className="animate-spin shrink-0" /> : <Sparkles size={13} className="shrink-0" />}
        <span className="truncate" data-testid="proposals-bar-text">{proposals.working ? "El agente está ordenando tu expediente…" : `${proposals.pending} sugerencias por revisar`}</span>
      </span>
      {proposals.pending >= 2 && (
        <button type="button" disabled={busy} onClick={all} data-testid="proposals-approve-all-btn" className={`${btn} bg-[#0284C7] hover:bg-[#0EA5E9] text-white shrink-0`}>
          {busy ? <Loader2 size={11} className="animate-spin" /> : <Check size={12} />} Aprobar todas ({proposals.pending})
        </button>
      )}
    </div>
  );
};
