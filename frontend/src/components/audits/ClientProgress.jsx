import { useState } from "react";
import { ArrowRightLeft, Banknote, Check, Download, FolderOpen, Plus, Trash2, Undo2, X } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { downloadFromApi } from "@/lib/download";
import { ChargesPanel, ReportCard } from "@/components/audits/ClientBilling";
import { BASE_DOCS, PAYMENT_STATUS, badgeCls, cardCls, fmtDateTime } from "@/components/audits/auditMeta";

const pill = "inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-600 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors";

export const run = async (request, onPortal, ok) => {
  try {
    const { data } = await request();
    if (data.documents) onPortal(data);
    else if (data.portal) onPortal(data.portal);
    if (ok) toast.success(ok);
    return true;
  } catch (err) {
    toast.error(formatApiErrorDetail(err.response?.data?.detail));
    return false;
  }
};

const PaymentCard = ({ clientId, portal, onPortal, onChanged }) => {
  const { payment, quote } = portal;
  const meta = PAYMENT_STATUS[payment.status];
  const accepted = quote?.status === "aceptada";
  const set = async (status) => (await run(() => api.post(`/admin/audit-clients/${clientId}/payment`, { status }), onPortal, status === "aprobado" ? "Pago aprobado" : "Pago devuelto a pendiente")) && onChanged();
  return (
    <div className={cardCls} data-testid="client-payment">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2 flex-wrap">
          <Banknote size={17} className="text-[#0284C7]" /> Pago
          <span className={`${badgeCls} ${meta.cls}`} data-testid="client-payment-status">{meta.label}</span>
        </h3>
        {payment.status !== "aprobado"
          ? <button type="button" onClick={() => set("aprobado")} data-testid="client-payment-approve-btn" className="inline-flex items-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-4 py-2 rounded-full text-xs transition-colors"><Check size={14} /> Aprobar pago</button>
          : <button type="button" onClick={() => set("pendiente")} data-testid="client-payment-revert-btn" className={pill}><Undo2 size={12} /> Volver a pendiente</button>}
      </div>
      <p className="text-xs text-slate-500 mt-2" data-testid="client-payment-note">
        {!accepted && "Aún no hay una cotización aceptada. "}
        {payment.status === "reportado" && `El cliente avisó que pagó el ${fmtDateTime(payment.reported_at)}. Verifica el voucher antes de aprobar. `}
        {payment.status === "aprobado" ? `Aprobado el ${fmtDateTime(payment.approved_at)}. El cliente ya puede subir documentos por su enlace.` : "Al aprobar, el cliente pasa a «En proceso» y se habilita la subida de documentos en su enlace."}
      </p>
      <ChargesPanel clientId={clientId} portal={portal} onPortal={onPortal} />
    </div>
  );
};

const FileItem = ({ clientId, file, onPortal }) => {
  const base = `/admin/audit-clients/${clientId}/files/${file.id}`;
  const download = () => downloadFromApi(base, { fallback: file.filename }).catch((e) => toast.error(e.message));
  const remove = () => window.confirm(`¿Eliminar «${file.filename}»?`) && run(async () => { await api.delete(base); return api.get(`/admin/audit-clients/${clientId}/portal`); }, onPortal, "Archivo eliminado");
  return (
    <li className="flex items-center gap-2 text-xs text-slate-600" data-testid={`client-file-${file.id}`}>
      <span className="truncate min-w-0">{file.filename}</span>
      <span className="text-slate-400 shrink-0">{fmtDateTime(file.created_at)}</span>
      {file.imported_to.length > 0 && <span className="text-emerald-600 shrink-0" data-testid={`client-file-imported-${file.id}`}>· en auditoría</span>}
      <button type="button" onClick={download} data-testid={`client-file-download-${file.id}`} title="Descargar" className="p-1 text-slate-400 hover:text-[#0284C7] transition-colors shrink-0"><Download size={13} /></button>
      <button type="button" onClick={remove} data-testid={`client-file-delete-${file.id}`} title="Eliminar" className="p-1 text-slate-400 hover:text-red-600 transition-colors shrink-0"><Trash2 size={13} /></button>
    </li>
  );
};

const DocsCard = ({ clientId, portal, audits, onPortal }) => {
  const { items, others } = portal.documents;
  const [custom, setCustom] = useState("");
  const save = (next) => run(() => api.put(`/admin/audit-clients/${clientId}/required-docs`, { items: next.map((i) => ({ id: i.id || "", name: i.name, received: !!i.manual })) }), onPortal);
  const add = (name) => save([...items, { name, manual: false }]);
  const addCustom = async (e) => {
    e.preventDefault();
    if (custom.trim().length < 2) return;
    if (await add(custom.trim())) setCustom("");
  };
  const available = BASE_DOCS.filter((d) => !items.some((i) => i.name === d));
  const done = items.filter((i) => i.received).length;
  const [auditId, setAuditId] = useState(audits[0]?.id || "");
  const all = [...items.flatMap((i) => i.files), ...others];
  const toImport = all.filter((f) => !f.imported_to.includes(auditId)).length;
  const importFiles = async () => {
    try {
      const { data } = await api.post(`/admin/audit-clients/${clientId}/files/import`, { audit_id: auditId });
      onPortal(data.portal);
      toast.success(`${data.imported} documento(s) pasados a la auditoría. La IA los está clasificando.`);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };
  return (
    <div className={cardCls} data-testid="client-required-docs">
      <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><FolderOpen size={17} className="text-[#0284C7]" /> Documentos requeridos</h3>
      <p className="text-xs text-slate-500 mt-1" data-testid="client-docs-summary">
        {items.length ? `${done} de ${items.length} recibidos.` : "Elige qué documentos debe subir este cliente."} El cliente los sube por su enlace cuando el pago está aprobado.
      </p>
      <ul className="mt-3 divide-y divide-slate-200">
        {items.map((item) => (
          <li key={item.id} className="py-3" data-testid={`client-doc-${item.id}`}>
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <p className="text-sm font-semibold text-[#0F172A] flex items-center gap-2 flex-wrap min-w-0">
                <span className="min-w-0">{item.name}</span>
                <span className={`${badgeCls} ${item.received ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-700"}`} data-testid={`client-doc-status-${item.id}`}>{item.received ? "Recibido" : "Pendiente"}</span>
              </p>
              <div className="flex items-center gap-1 shrink-0">
                {item.files.length === 0 && (
                  <button type="button" onClick={() => save(items.map((i) => (i.id === item.id ? { ...i, manual: !i.manual } : i)))} data-testid={`client-doc-toggle-${item.id}`} className={pill}>
                    {item.manual ? <><Undo2 size={12} /> Marcar pendiente</> : <><Check size={12} /> Marcar recibido</>}
                  </button>
                )}
                <button type="button" onClick={() => save(items.filter((i) => i.id !== item.id))} data-testid={`client-doc-remove-${item.id}`} title="Quitar de la lista" className="p-2 text-slate-400 hover:text-red-600 transition-colors"><X size={15} /></button>
              </div>
            </div>
            {item.files.length > 0 && <ul className="mt-1.5 space-y-0.5">{item.files.map((f) => <FileItem key={f.id} clientId={clientId} file={f} onPortal={onPortal} />)}</ul>}
          </li>
        ))}
        {others.length > 0 && (
          <li className="py-3" data-testid="client-doc-others">
            <p className="text-sm font-semibold text-[#0F172A]">Otros documentos</p>
            <ul className="mt-1.5 space-y-0.5">{others.map((f) => <FileItem key={f.id} clientId={clientId} file={f} onPortal={onPortal} />)}</ul>
          </li>
        )}
      </ul>
      {all.length > 0 && (
        <div className="mt-3 bg-slate-50 border border-slate-200 p-3 flex items-center gap-2 flex-wrap" data-testid="client-files-import">
          {audits.length === 0
            ? <p className="text-xs text-slate-500" data-testid="client-files-import-no-audit">Para analizar estos documentos con IA, crea primero una auditoría para este cliente (más abajo).</p>
            : (
              <>
                <select value={auditId} onChange={(e) => setAuditId(e.target.value)} data-testid="client-files-import-audit-select" className="flex-1 min-w-[160px] border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2 text-xs bg-white">
                  {audits.map((a) => <option key={a.id} value={a.id}>{a.condominium_name} — {a.period}</option>)}
                </select>
                <button type="button" disabled={!toImport} onClick={importFiles} data-testid="client-files-import-btn" className="inline-flex items-center gap-1.5 bg-[#0F172A] hover:bg-slate-800 disabled:opacity-50 text-white font-semibold px-4 py-2 rounded-full text-xs transition-colors shrink-0">
                  <ArrowRightLeft size={13} /> {toImport ? `Pasar ${toImport} a la auditoría` : "Todo está en la auditoría"}
                </button>
              </>
            )}
        </div>
      )}
      {available.length > 0 && (
        <div className="mt-3 flex gap-2 flex-wrap" data-testid="client-docs-base">
          {available.map((d, i) => (
            <button key={d} type="button" onClick={() => add(d)} data-testid={`client-doc-add-base-${i}`} className={pill}><Plus size={12} /> {d}</button>
          ))}
        </div>
      )}
      <form onSubmit={addCustom} className="mt-3 flex gap-2">
        <input value={custom} onChange={(e) => setCustom(e.target.value)} maxLength={120} placeholder="Otro documento (ej. contrato con la administradora)" data-testid="client-doc-custom-input" className="flex-1 min-w-0 border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2 text-sm transition-colors" />
        <button type="submit" data-testid="client-doc-custom-add-btn" className="inline-flex items-center gap-1.5 border border-[#0284C7] text-[#0284C7] hover:bg-sky-50 font-semibold px-4 py-2 rounded-full text-xs transition-colors shrink-0"><Plus size={14} /> Agregar</button>
      </form>
    </div>
  );
};

export const ClientProgress = ({ clientId, portal, audits, onPortal, onChanged }) => (
  <>
    <PaymentCard clientId={clientId} portal={portal} onPortal={onPortal} onChanged={onChanged} />
    <DocsCard key={audits.length} clientId={clientId} portal={portal} audits={audits} onPortal={onPortal} />
    <ReportCard clientId={clientId} portal={portal} audits={audits} onPortal={onPortal} onChanged={onChanged} />
  </>
);
