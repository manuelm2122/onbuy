import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Save, Trash2, MessagesSquare, MessageCircle, Mail, FilePlus2, Link2, History } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { STAGES, cardCls, inputCls, labelCls, fmtDateTime } from "@/components/audits/auditMeta";
import { LinkRow, createIntakeLink } from "@/components/audits/IntakeLinks";
import { ClientQuotes } from "@/components/audits/ClientQuotes";
import { ClientProgress } from "@/components/audits/ClientProgress";
import { ClientMessages } from "@/components/audits/ClientMessages";

const FIELDS = [
  ["full_name", "Nombres y apellidos", true],
  ["dni", "DNI"],
  ["phone", "Teléfono"],
  ["email", "Correo"],
  ["position", "Cargo (ej. presidente de junta)"],
  ["company_name", "Empresa o condominio a auditar"],
  ["company_ruc", "RUC"],
  ["company_address", "Dirección"],
  ["district", "Distrito"],
  ["units", "N.º de unidades"],
  ["period", "Periodo a auditar"],
];
const AREAS = [["purpose", "Motivo de la auditoría"], ["docs_available", "Documentación disponible"], ["notes", "Notas internas"]];

const ClientForm = ({ form, setForm, onBack, onSaved, onDeleted, onOpenCase }) => {
  const [saving, setSaving] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (form.id) {
        await api.put(`/admin/audit-clients/${form.id}`, form);
        toast.success("Ficha guardada");
        onSaved(form.id);
      } else {
        const { data } = await api.post("/admin/audit-clients", form);
        toast.success(data.already_existed ? "Ya existía una ficha con ese correo" : "Cliente creado con su expediente");
        onSaved(data.id);
      }
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setSaving(false);
    }
  };
  const remove = async () => {
    if (!window.confirm(`¿Eliminar la ficha de ${form.full_name}? El expediente y las auditorías se conservan.`)) return;
    await api.delete(`/admin/audit-clients/${form.id}`);
    toast.success("Ficha eliminada");
    onDeleted();
  };
  return (
    <form onSubmit={save} className={`${cardCls} space-y-5`}>
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <button type="button" onClick={onBack} className="inline-flex items-center gap-2 text-sm text-slate-500 hover:text-[#0F172A] transition-colors" data-testid="audit-client-back-btn">
          <ArrowLeft size={16} /> Clientes
        </button>
        {form.id && (
          <div className="flex items-center gap-2 flex-wrap">
            {form.case_id && (
              <button type="button" onClick={() => onOpenCase(form.case_id)} data-testid="audit-client-open-case-btn" className="inline-flex items-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-5 py-2 rounded-full text-sm transition-colors">
                <MessagesSquare size={15} /> Abrir expediente con IA
              </button>
            )}
            {form.phone && <a href={`https://wa.me/${form.phone.replace(/\D/g, "")}`} target="_blank" rel="noopener noreferrer" data-testid="audit-client-whatsapp-link" className="p-2 text-slate-400 hover:text-[#25D366] transition-colors" title="WhatsApp"><MessageCircle size={18} /></a>}
            {form.email && <a href={`mailto:${form.email}`} data-testid="audit-client-email-link" className="p-2 text-slate-400 hover:text-[#0284C7] transition-colors" title="Correo"><Mail size={18} /></a>}
            <button type="button" onClick={remove} data-testid="audit-client-delete-btn" className="p-2 text-slate-400 hover:text-red-600 transition-colors" title="Eliminar ficha"><Trash2 size={18} /></button>
          </div>
        )}
      </div>
      <h3 className="font-heading font-bold text-[#0F172A]">{form.id ? "Ficha del cliente" : "Nuevo cliente de auditoría"}</h3>
      {form.client_message && (
        <p className="text-sm bg-sky-50 border border-sky-200 text-slate-700 p-3" data-testid="audit-client-message"><b>Mensaje del cliente:</b> {form.client_message}</p>
      )}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {FIELDS.map(([k, text, required]) => (
          <div key={k}>
            <label className={labelCls}>{text}</label>
            <input required={!!required} value={form[k] || ""} onChange={set(k)} data-testid={`audit-client-${k}-input`} className={inputCls} />
          </div>
        ))}
        <div>
          <label className={labelCls}>Comprobante</label>
          <select value={form.billing_doc || ""} onChange={set("billing_doc")} data-testid="audit-client-billing-doc-select" className={inputCls}>
            <option value="">Sin definir</option>
            <option value="boleta">Boleta</option>
            <option value="factura">Factura</option>
          </select>
        </div>
        <div>
          <label className={labelCls}>Etapa</label>
          <select value={form.status} onChange={set("status")} data-testid="audit-client-status-select" className={inputCls}>
            {Object.entries(STAGES).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
          </select>
        </div>
      </div>
      <div className="grid lg:grid-cols-3 gap-4">
        {AREAS.map(([k, text]) => (
          <div key={k}>
            <label className={labelCls}>{text}</label>
            <textarea rows={3} value={form[k] || ""} onChange={set(k)} data-testid={`audit-client-${k}-input`} className={`${inputCls} resize-y`} />
          </div>
        ))}
      </div>
      <button type="submit" disabled={saving} data-testid="audit-client-save-btn" className="inline-flex items-center gap-2 bg-[#0F172A] hover:bg-slate-800 disabled:opacity-60 text-white font-semibold px-8 py-3 rounded-full text-sm transition-colors">
        <Save size={16} /> {saving ? "Guardando…" : "Guardar ficha"}
      </button>
    </form>
  );
};

const ClientAudits = ({ client, audits, onChanged }) => {
  const [period, setPeriod] = useState(client.period || "");
  const create = async () => {
    if (period.trim().length < 2) return toast.error("Indica el periodo a auditar (ej. 2025)");
    if (!client.company_name) return toast.error("Completa y guarda primero el nombre de la empresa o condominio");
    try {
      await api.post("/audits", { condominium_name: client.company_name, address: client.company_address || null, district: client.district || null, period: period.trim(), client_id: client.id });
      toast.success("Auditoría creada");
      onChanged();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };
  return (
    <div className={cardCls} data-testid="audit-client-audits">
      <h3 className="font-heading font-bold text-[#0F172A]">Auditorías de este cliente</h3>
      <div className="mt-4 flex gap-3 flex-wrap">
        <input value={period} onChange={(e) => setPeriod(e.target.value)} placeholder="Periodo (ej. Enero–Diciembre 2025)" data-testid="audit-client-period-new-input" className="flex-1 min-w-[180px] border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm" />
        <button type="button" onClick={create} data-testid="audit-client-new-audit-btn" className="inline-flex items-center gap-2 border border-[#0284C7] text-[#0284C7] hover:bg-sky-50 font-semibold px-5 py-2.5 rounded-full text-sm transition-colors">
          <FilePlus2 size={15} /> Nueva auditoría
        </button>
      </div>
      <ul className="mt-4 divide-y divide-slate-200">
        {audits.map((a) => (
          <li key={a.id} className="py-3 flex items-center justify-between gap-3">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-[#0F172A] truncate">{a.condominium_name}</p>
              <p className="text-xs text-slate-500">{a.period} · {a.status}</p>
            </div>
            <Link to={`/panel/auditoria/${a.id}`} data-testid={`audit-client-audit-link-${a.id}`} className="text-sm font-semibold text-[#0284C7] hover:text-[#0EA5E9] transition-colors shrink-0">Abrir</Link>
          </li>
        ))}
        {audits.length === 0 && <li className="py-6 text-sm text-slate-500">Aún no hay auditorías para este cliente.</li>}
      </ul>
    </div>
  );
};

export const ClientDetail = ({ clientId, initial, onBack, onChanged, onOpenCase }) => {
  const [form, setForm] = useState(initial);
  const [detail, setDetail] = useState(null);
  const [id, setId] = useState(clientId);
  const [portal, setPortal] = useState(null);

  const load = useCallback(async (cid) => {
    try {
      const [{ data }, { data: p }] = await Promise.all([api.get(`/admin/audit-clients/${cid}`), api.get(`/admin/audit-clients/${cid}/portal`)]);
      setForm(data.client);
      setDetail(data);
      setPortal(p);
    } catch {
      toast.error("No se pudo cargar la ficha");
    }
  }, []);
  useEffect(() => {
    if (id) load(id);
  }, [id, load]);

  const refresh = () => {
    load(id);
    onChanged();
  };
  const saved = (cid) => {
    setId(cid);
    load(cid);
    onChanged();
  };
  const newLink = async () => (await createIntakeLink({ client_id: id })) && load(id);

  return (
    <div className="space-y-6" data-testid="audit-client-detail">
      <ClientForm form={form} setForm={setForm} onBack={onBack} onSaved={saved} onDeleted={() => { onChanged(); onBack(); }} onOpenCase={onOpenCase} />
      {detail && (
        <>
          <div className={cardCls} data-testid="client-links">
            <div className="flex items-center justify-between gap-3 flex-wrap">
              <div>
                <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><Link2 size={17} className="text-[#0284C7]" /> Enlace del cliente</h3>
                <p className="text-xs text-slate-500 mt-1">Con este enlace el cliente completa sus datos y luego ve su cotización, paga y sube documentos, sin crear una cuenta. Vence a los 30 días si no lo usa.</p>
              </div>
              <button type="button" onClick={newLink} data-testid="client-link-new-btn" className="inline-flex items-center gap-2 border border-[#0284C7] text-[#0284C7] hover:bg-sky-50 font-semibold px-4 py-2 rounded-full text-xs transition-colors">
                <Link2 size={14} /> Generar enlace
              </button>
            </div>
            <ul className="mt-3 divide-y divide-slate-200">
              {detail.links.map((l) => <LinkRow key={l.id} link={l} phone={form.phone} onChanged={() => load(id)} />)}
              {detail.links.length === 0 && <li className="py-4 text-sm text-slate-500" data-testid="client-links-empty">Aún no se ha generado ningún enlace para este cliente.</li>}
            </ul>
          </div>
          <ClientQuotes client={detail.client} quotes={detail.quotes} onChanged={refresh} />
          {portal && <ClientProgress clientId={id} portal={portal} audits={detail.audits} onPortal={setPortal} onChanged={refresh} />}
          {portal && <ClientMessages client={detail.client} portal={portal} links={detail.links} initialTemplate={initial.followTemplate} />}
          <ClientAudits key={detail.client.id} client={detail.client} audits={detail.audits} onChanged={refresh} />
          <div className={cardCls} data-testid="client-history">
            <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><History size={17} className="text-[#0284C7]" /> Historial</h3>
            <ul className="mt-3 space-y-2">
              {[...detail.client.history].reverse().map((h, i) => (
                <li key={i} className="text-sm text-slate-600 flex gap-3">
                  <span className="text-[11px] text-slate-400 shrink-0 w-28 pt-0.5">{fmtDateTime(h.at)}</span>
                  <span className="min-w-0">{h.text}</span>
                </li>
              ))}
              {detail.client.history.length === 0 && <li className="text-sm text-slate-500">Sin movimientos registrados.</li>}
            </ul>
          </div>
        </>
      )}
      {!detail && id && <p className="text-sm text-slate-400 text-center py-6">Cargando ficha…</p>}
    </div>
  );
};
