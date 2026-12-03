import { useEffect, useState } from "react";
import { Plus, Trash2, Download, Send, Check, X, Ban, Pencil, FileText } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { QUOTE_STATUS, badgeCls, cardCls, inputCls, labelCls, money, fmtDate, suggestRate } from "@/components/audits/auditMeta";

const IGV = 0.18;
const blank = (client) => ({
  items: [{ description: `Auditoría de ${client.company_name || "condominio"}${client.period ? ` — periodo ${client.period}` : ""}`, amount: "" }],
  discount: "", delivery: "", payment_terms: "50 % al aceptar la cotización y 50 % contra entrega del informe.", valid_days: 15, notes: "",
});

const totals = (form) => {
  const gross = form.items.reduce((s, i) => s + (Number(i.amount) || 0), 0);
  const total = gross - (Number(form.discount) || 0);
  const base = total / (1 + IGV);
  return { gross, total, base, igv: total - base };
};

const QuoteDialog = ({ client, editing, open, onOpenChange, onSaved }) => {
  const [form, setForm] = useState(null);
  const [saving, setSaving] = useState(false);
  const [tiers, setTiers] = useState([]);
  const [calc, setCalc] = useState({ units: client.units || "", years: 1 });
  useEffect(() => {
    if (open) api.get("/admin/audit-tools/rates").then(({ data }) => setTiers(data.tiers)).catch(() => {});
  }, [open]);
  useEffect(() => {
    if (open) setForm(editing ? { ...editing, items: editing.items.map((i) => ({ ...i })), discount: editing.discount || "" } : blank(client));
  }, [open, editing, client]);
  if (!form) return null;
  const t = totals(form);
  const suggestion = suggestRate(tiers, calc.units, calc.years);
  const setItem = (idx, key, value) => setForm({ ...form, items: form.items.map((it, i) => (i === idx ? { ...it, [key]: value } : it)) });
  const save = async (e) => {
    e.preventDefault();
    if (t.total <= 0) return toast.error("El total debe ser mayor que cero");
    setSaving(true);
    const payload = {
      items: form.items.map((i) => ({ description: i.description.trim(), amount: Number(i.amount) })),
      discount: Number(form.discount) || 0, delivery: form.delivery, payment_terms: form.payment_terms,
      valid_days: Number(form.valid_days) || 15, notes: form.notes,
    };
    try {
      const base = `/admin/audit-clients/${client.id}/quotes`;
      if (editing) await api.put(`${base}/${editing.id}`, payload);
      else await api.post(base, payload);
      toast.success(editing ? "Cotización actualizada" : "Cotización creada");
      onSaved();
      onOpenChange(false);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setSaving(false);
    }
  };
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl" data-testid="quote-dialog">
        <DialogHeader>
          <DialogTitle>{editing ? `Editar cotización ${editing.number}` : "Nueva cotización"}</DialogTitle>
          <DialogDescription>Los importes se ingresan en soles con IGV incluido; el desglose se calcula solo.</DialogDescription>
        </DialogHeader>
        <form onSubmit={save} className="space-y-4">
          {!editing && tiers.length > 0 && (
            <div className="bg-sky-50 border border-sky-200 p-3 flex items-end gap-3 flex-wrap" data-testid="quote-rate-suggest">
              <div className="w-24">
                <label className={labelCls}>Unidades</label>
                <input type="number" min="1" value={calc.units} onChange={(e) => setCalc({ ...calc, units: e.target.value })} data-testid="quote-rate-units-input" className={inputCls} />
              </div>
              <div className="w-24">
                <label className={labelCls}>Años a auditar</label>
                <input type="number" min="1" value={calc.years} onChange={(e) => setCalc({ ...calc, years: e.target.value })} data-testid="quote-rate-years-input" className={inputCls} />
              </div>
              <p className="text-sm text-slate-700 flex-1 min-w-[140px] pb-2" data-testid="quote-rate-result">
                {suggestion ? <>Precio sugerido: <b className="text-[#0F172A]">{money(suggestion)}</b></> : calc.units ? "Fuera del tarifario: cotiza a medida." : "Indica las unidades para sugerir un precio."}
              </p>
              <button type="button" disabled={!suggestion} onClick={() => setItem(0, "amount", String(suggestion))} data-testid="quote-rate-apply-btn" className="mb-1 border border-[#0284C7] text-[#0284C7] hover:bg-white disabled:opacity-40 font-semibold px-4 py-2 rounded-full text-xs transition-colors">Usar este precio</button>
            </div>
          )}
          <div className="space-y-2">
            <p className={labelCls}>Conceptos</p>
            {form.items.map((it, i) => (
              <div key={i} className="flex gap-2 items-start">
                <input required minLength={2} value={it.description} onChange={(e) => setItem(i, "description", e.target.value)} placeholder="Descripción" data-testid={`quote-item-description-${i}`} className={`${inputCls} mt-0 flex-1 min-w-0`} />
                <input required type="number" min="0.01" step="0.01" value={it.amount} onChange={(e) => setItem(i, "amount", e.target.value)} placeholder="S/" data-testid={`quote-item-amount-${i}`} className={`${inputCls} mt-0 w-24 sm:w-32 shrink-0`} />
                <button type="button" disabled={form.items.length === 1} onClick={() => setForm({ ...form, items: form.items.filter((_, x) => x !== i) })} data-testid={`quote-item-remove-${i}`} className="p-2.5 text-slate-400 hover:text-red-600 disabled:opacity-30 transition-colors shrink-0" title="Quitar concepto"><Trash2 size={15} /></button>
              </div>
            ))}
            <button type="button" onClick={() => setForm({ ...form, items: [...form.items, { description: "", amount: "" }] })} data-testid="quote-add-item-btn" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0284C7] hover:text-[#0EA5E9] transition-colors">
              <Plus size={14} /> Agregar concepto
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className={labelCls}>Descuento (S/)</label>
              <input type="number" min="0" step="0.01" value={form.discount} onChange={(e) => setForm({ ...form, discount: e.target.value })} data-testid="quote-discount-input" className={inputCls} />
            </div>
            <div>
              <label className={labelCls}>Vigencia (días)</label>
              <input type="number" min="1" max="180" value={form.valid_days} onChange={(e) => setForm({ ...form, valid_days: e.target.value })} data-testid="quote-valid-days-input" className={inputCls} />
            </div>
            <div className="sm:col-span-2">
              <label className={labelCls}>Plazo de entrega</label>
              <input value={form.delivery} onChange={(e) => setForm({ ...form, delivery: e.target.value })} placeholder="Ej. 10 días hábiles desde la recepción de los documentos" data-testid="quote-delivery-input" className={inputCls} />
            </div>
            <div className="sm:col-span-2">
              <label className={labelCls}>Forma de pago</label>
              <input value={form.payment_terms} onChange={(e) => setForm({ ...form, payment_terms: e.target.value })} data-testid="quote-payment-terms-input" className={inputCls} />
            </div>
            <div className="sm:col-span-2">
              <label className={labelCls}>Observaciones</label>
              <textarea rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} data-testid="quote-notes-input" className={`${inputCls} resize-y`} />
            </div>
          </div>
          <dl className="bg-slate-50 border border-slate-200 p-4 text-sm space-y-1" data-testid="quote-totals">
            <div className="flex justify-between gap-3"><dt className="text-slate-500">Valor de venta (sin IGV)</dt><dd className="tabular-nums" data-testid="quote-base">{money(t.base)}</dd></div>
            <div className="flex justify-between gap-3"><dt className="text-slate-500">IGV (18 %)</dt><dd className="tabular-nums" data-testid="quote-igv">{money(t.igv)}</dd></div>
            <div className="flex justify-between gap-3 font-bold text-[#0F172A]"><dt>Total a pagar</dt><dd className="tabular-nums" data-testid="quote-total">{money(t.total)}</dd></div>
          </dl>
          <button type="submit" disabled={saving} data-testid="quote-save-btn" className="w-full bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors">
            {saving ? "Guardando…" : editing ? "Guardar cambios" : "Crear cotización"}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  );
};

const ACTIONS = {
  borrador: [["enviada", "Marcar enviada", Send], ["anulada", "Anular", Ban]],
  enviada: [["aceptada", "Aceptada", Check], ["rechazada", "Rechazada", X], ["anulada", "Anular", Ban]],
  vencida: [["aceptada", "Aceptada", Check], ["rechazada", "Rechazada", X], ["anulada", "Anular", Ban]],
};
const actionCls = "inline-flex items-center gap-1 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-600 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors";

export const ClientQuotes = ({ client, quotes, onChanged }) => {
  const [dialog, setDialog] = useState(null);
  const base = `/admin/audit-clients/${client.id}/quotes`;
  const setStatus = async (q, status) => {
    try {
      await api.post(`${base}/${q.id}/status`, { status });
      toast.success(`Cotización ${q.number}: ${QUOTE_STATUS[status].label.toLowerCase()}`);
      onChanged();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };
  const download = async (q) => {
    try {
      const { data } = await api.get(`${base}/${q.id}/pdf`, { responseType: "blob" });
      const url = URL.createObjectURL(data);
      const a = Object.assign(document.createElement("a"), { href: url, download: `Cotizacion_${q.number}.pdf` });
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("No se pudo generar el PDF");
    }
  };
  return (
    <div className={cardCls} data-testid="client-quotes">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><FileText size={17} className="text-[#0284C7]" /> Cotizaciones</h3>
        <button type="button" onClick={() => setDialog({})} data-testid="quote-new-btn" className="inline-flex items-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-4 py-2 rounded-full text-xs transition-colors">
          <Plus size={14} /> Nueva cotización
        </button>
      </div>
      <ul className="mt-4 divide-y divide-slate-200">
        {quotes.map((q) => (
          <li key={q.id} className="py-3" data-testid={`quote-row-${q.id}`}>
            <div className="flex items-start justify-between gap-3 flex-wrap">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-[#0F172A] flex items-center gap-2 flex-wrap">
                  {q.number} <span className={`${badgeCls} ${QUOTE_STATUS[q.status].cls}`} data-testid={`quote-status-${q.id}`}>{QUOTE_STATUS[q.status].label}</span>
                </p>
                <p className="text-xs text-slate-500 mt-0.5">{fmtDate(q.created_at)} · válida hasta {fmtDate(q.valid_until)}</p>
                <p className="text-xs text-slate-500 truncate">{q.items.map((i) => i.description).join(" · ")}</p>
              </div>
              <div className="text-right shrink-0">
                <p className="font-heading font-bold text-[#0F172A] tabular-nums" data-testid={`quote-row-total-${q.id}`}>{money(q.total)}</p>
                <p className="text-[10px] text-slate-400">Base {money(q.base)} + IGV {money(q.igv)}</p>
              </div>
            </div>
            <div className="mt-2 flex items-center gap-2 flex-wrap">
              <button type="button" onClick={() => download(q)} data-testid={`quote-pdf-btn-${q.id}`} className={actionCls}><Download size={12} /> PDF</button>
              {q.status === "borrador" && <button type="button" onClick={() => setDialog({ editing: q })} data-testid={`quote-edit-btn-${q.id}`} className={actionCls}><Pencil size={12} /> Editar</button>}
              {(ACTIONS[q.status] || []).map(([status, text, Icon]) => (
                <button key={status} type="button" onClick={() => setStatus(q, status)} data-testid={`quote-${status}-btn-${q.id}`} className={actionCls}><Icon size={12} /> {text}</button>
              ))}
            </div>
          </li>
        ))}
        {quotes.length === 0 && <li className="py-6 text-sm text-slate-500" data-testid="quotes-empty">Aún no hay cotizaciones para este cliente.</li>}
      </ul>
      <QuoteDialog client={client} editing={dialog?.editing} open={!!dialog} onOpenChange={(o) => !o && setDialog(null)} onSaved={onChanged} />
    </div>
  );
};
