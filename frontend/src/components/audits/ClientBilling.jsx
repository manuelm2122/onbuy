import { useRef, useState } from "react";
import { Download, FileCheck2, Plus, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { downloadFromApi } from "@/lib/download";
import { CHARGE_KINDS, cardCls, fmtDateTime, money } from "@/components/audits/auditMeta";
import { run } from "@/components/audits/ClientProgress";

const field = "border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2 text-sm transition-colors bg-white min-w-0";
const today = () => new Date().toLocaleDateString("en-CA");

export const ChargesPanel = ({ clientId, portal, onPortal }) => {
  const { billing } = portal;
  const [form, setForm] = useState({ amount: "", date: today(), concept: "adelanto", note: "" });
  const base = `/admin/audit-clients/${clientId}/charges`;
  const add = async (e) => {
    e.preventDefault();
    if (!(Number(form.amount) > 0)) return toast.error("Indica el monto cobrado");
    const concept = billing.charges.length ? "saldo" : "adelanto";
    if (await run(() => api.post(base, { ...form, amount: Number(form.amount) }), onPortal, "Cobro registrado")) setForm({ amount: "", date: today(), concept, note: "" });
  };
  const remove = (c) => window.confirm(`¿Anular el cobro de ${money(c.amount)}?`) && run(() => api.delete(`${base}/${c.id}`), onPortal, "Cobro anulado");
  return (
    <div className="mt-5 border-t border-slate-200 pt-4" data-testid="client-charges">
      <dl className="grid grid-cols-3 gap-2 text-center">
        {[["Total cotizado", billing.total, "total"], ["Cobrado", billing.paid, "paid"], ["Saldo por cobrar", billing.balance, "balance"]].map(([text, value, key]) => (
          <div key={key} className="bg-slate-50 border border-slate-200 p-2.5 min-w-0">
            <dt className="text-[10px] tracking-[0.1em] uppercase text-slate-500 font-semibold truncate">{text}</dt>
            <dd className="font-heading font-bold text-[#0F172A] tabular-nums text-sm sm:text-base mt-0.5" data-testid={`client-billing-${key}`}>{money(value)}</dd>
          </div>
        ))}
      </dl>
      <ul className="mt-3 divide-y divide-slate-200">
        {billing.charges.map((c) => (
          <li key={c.id} className="py-2 flex items-center justify-between gap-3 text-sm" data-testid={`client-charge-${c.id}`}>
            <span className="min-w-0 text-slate-600 truncate">{c.date} · {CHARGE_KINDS[c.concept]}{c.note ? ` · ${c.note}` : ""}</span>
            <span className="flex items-center gap-1 shrink-0">
              <b className="tabular-nums text-[#0F172A]">{money(c.amount)}</b>
              <button type="button" onClick={() => remove(c)} data-testid={`client-charge-remove-${c.id}`} title="Anular cobro" className="p-1.5 text-slate-400 hover:text-red-600 transition-colors"><Trash2 size={14} /></button>
            </span>
          </li>
        ))}
      </ul>
      <form onSubmit={add} className="mt-3 grid grid-cols-2 sm:grid-cols-[1fr_1fr_1fr_2fr_auto] gap-2">
        <input type="number" min="0.01" step="0.01" placeholder="Monto S/" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} data-testid="client-charge-amount-input" className={field} />
        <input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} data-testid="client-charge-date-input" className={field} />
        <select value={form.concept} onChange={(e) => setForm({ ...form, concept: e.target.value })} data-testid="client-charge-concept-select" className={field}>
          {Object.entries(CHARGE_KINDS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <input placeholder="Nota (n.º de operación, banco…)" maxLength={200} value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} data-testid="client-charge-note-input" className={field} />
        <button type="submit" data-testid="client-charge-add-btn" className="col-span-2 sm:col-span-1 inline-flex items-center justify-center gap-1.5 border border-[#0284C7] text-[#0284C7] hover:bg-sky-50 font-semibold px-4 py-2 rounded-full text-xs transition-colors"><Plus size={14} /> Registrar cobro</button>
      </form>
    </div>
  );
};

export const ReportCard = ({ clientId, portal, audits, onPortal, onChanged }) => {
  const input = useRef(null);
  const [auditId, setAuditId] = useState("");
  const ready = audits.filter((a) => a.status === "completada");
  const publish = async (fd) => (await run(() => api.post(`/admin/audit-clients/${clientId}/report`, fd), onPortal, "Informe publicado en el enlace del cliente")) && onChanged();
  const upload = (e) => {
    const fd = new FormData();
    fd.append("file", e.target.files[0]);
    e.target.value = "";
    publish(fd);
  };
  const fromAudit = () => {
    const fd = new FormData();
    fd.append("audit_id", auditId || ready[0].id);
    publish(fd);
  };
  const remove = (r) => window.confirm(`¿Retirar «${r.filename}» del enlace del cliente?`) &&
    run(async () => { await api.delete(`/admin/audit-clients/${clientId}/files/${r.id}`); return api.get(`/admin/audit-clients/${clientId}/portal`); }, onPortal, "Informe retirado");
  return (
    <div className={cardCls} data-testid="client-report">
      <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><FileCheck2 size={17} className="text-[#0284C7]" /> Entrega del informe</h3>
      <p className="text-xs text-slate-500 mt-1">El cliente lo descarga desde su mismo enlace, sin cuenta. Al publicarlo pasa a «Entregado».{portal.billing.balance > 0 ? ` Ojo: aún tiene un saldo por cobrar de ${money(portal.billing.balance)}.` : ""}</p>
      <ul className="mt-3 space-y-1.5">
        {portal.reports.map((r) => (
          <li key={r.id} className="flex items-center gap-2 text-sm text-slate-700" data-testid={`client-report-${r.id}`}>
            <span className="truncate min-w-0">{r.filename}</span>
            <span className="text-xs text-slate-400 shrink-0">{fmtDateTime(r.created_at)}</span>
            <button type="button" onClick={() => downloadFromApi(`/admin/audit-clients/${clientId}/files/${r.id}`, { fallback: r.filename }).catch((e) => toast.error(e.message))} data-testid={`client-report-download-${r.id}`} title="Descargar" className="p-1 text-slate-400 hover:text-[#0284C7] transition-colors shrink-0"><Download size={14} /></button>
            <button type="button" onClick={() => remove(r)} data-testid={`client-report-remove-${r.id}`} title="Retirar" className="p-1 text-slate-400 hover:text-red-600 transition-colors shrink-0"><Trash2 size={14} /></button>
          </li>
        ))}
      </ul>
      <div className="mt-3 flex items-center gap-2 flex-wrap">
        <input ref={input} type="file" accept=".pdf" onChange={upload} className="hidden" data-testid="client-report-file-input" />
        <button type="button" onClick={() => input.current.click()} data-testid="client-report-upload-btn" className="inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-4 py-2 rounded-full text-xs transition-colors"><Upload size={13} /> Subir informe (PDF)</button>
        {ready.length > 0 && (
          <>
            <select value={auditId || ready[0].id} onChange={(e) => setAuditId(e.target.value)} data-testid="client-report-audit-select" className={`${field} text-xs flex-1`}>
              {ready.map((a) => <option key={a.id} value={a.id}>{a.condominium_name} — {a.period}</option>)}
            </select>
            <button type="button" onClick={fromAudit} data-testid="client-report-from-audit-btn" className="inline-flex items-center gap-1.5 border border-[#0284C7] text-[#0284C7] hover:bg-sky-50 font-semibold px-4 py-2 rounded-full text-xs transition-colors shrink-0">Publicar el informe de esta auditoría</button>
          </>
        )}
      </div>
    </div>
  );
};
