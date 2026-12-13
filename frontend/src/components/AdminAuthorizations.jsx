import { useEffect, useState, useCallback } from "react";
import { BadgeCheck, Ban, Building2, ShieldCheck, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { STATUS_META, PAYMENT_META } from "@/components/panel/badges";
import { confirmDialog } from "@/components/panel/confirm";
import { EmptyState, FilterChips, ICON_BTN_DANGER, InfoNote, LoadingState, Pill, ResultCount, SearchInput, Section, TD, TH, THEAD, TR, Toolbar, ToolbarRow, matches } from "@/components/panel/kit";

const pillBtn = "inline-flex items-center gap-1.5 disabled:opacity-60 font-semibold px-3.5 py-2 rounded-full text-xs transition-colors";

const AuthRow = ({ a, acting, onAct, onRemove }) => {
  const status = STATUS_META[a.status] || STATUS_META.pendiente;
  const payment = PAYMENT_META[a.payment_status] || PAYMENT_META.pendiente_pago;
  const busy = acting === a.id;
  return (
    <tr className={TR} data-testid={`auth-row-${a.id}`}>
      <td className={TD}>
        <p className="font-semibold text-[#0F172A]">{a.owner_name}</p>
        <p className="text-xs text-slate-400 break-all">{a.owner_email}</p>
      </td>
      <td className={TD}>
        <p className="text-[#0F172A]">{a.condominium_name}</p>
        <p className="text-xs text-slate-400">{a.district || ""}</p>
      </td>
      <td className={`${TD} text-slate-600 hidden md:table-cell`}>{a.period}</td>
      <td className={`${TD} text-slate-600 hidden sm:table-cell`}>{a.document_count}</td>
      <td className={`${TD} hidden sm:table-cell`}><Pill className={status.cls}>{status.label}</Pill></td>
      <td className={TD}><Pill className={payment.cls}>{payment.label}</Pill></td>
      <td className={`${TD} text-right`}>
        <div className="inline-flex items-center gap-1">
          {a.payment_status === "pendiente_pago" ? (
            <button onClick={() => onAct(a, "authorize")} disabled={busy} data-testid={`authorize-audit-btn-${a.id}`} className={`${pillBtn} bg-[#0284C7] hover:bg-[#0EA5E9] text-white`}>
              <BadgeCheck size={14} /> {busy ? "Autorizando…" : "Autorizar"}
            </button>
          ) : (
            <button onClick={() => onAct(a, "revoke")} disabled={busy} data-testid={`revoke-audit-btn-${a.id}`} className={`${pillBtn} border border-slate-300 hover:border-red-400 hover:text-red-600 text-slate-500`}>
              <Ban size={14} /> {busy ? "Revocando…" : "Revocar"}
            </button>
          )}
          <button onClick={() => onRemove(a)} disabled={busy} data-testid={`admin-delete-audit-btn-${a.id}`} title="Eliminar auditoría por completo" className={ICON_BTN_DANGER}><Trash2 size={15} /></button>
        </div>
      </td>
    </tr>
  );
};

export const AdminAuthorizations = () => {
  const [audits, setAudits] = useState(null);
  const [acting, setActing] = useState(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("");

  const load = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/audits");
      setAudits(data);
    } catch {
      toast.error("No se pudieron cargar las auditorías");
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const run = async (id, request) => {
    setActing(id);
    try {
      const { data } = await request();
      toast.success(data.message);
      load();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setActing(null);
    }
  };

  const act = async (a, action) => {
    if (action === "revoke" && !(await confirmDialog({ title: "¿Revocar la autorización?", description: `La auditoría "${a.condominium_name}" volverá a quedar bloqueada para el análisis con IA.`, confirmLabel: "Revocar" }))) return;
    run(a.id, () => api.post(`/admin/audits/${a.id}/${action}`));
  };

  const removeAudit = async (a) => {
    const ok = await confirmDialog({ title: "¿Eliminar esta auditoría?", description: `"${a.condominium_name}" y todos sus documentos se borrarán de forma permanente.`, confirmLabel: "Eliminar auditoría" });
    if (ok) run(a.id, () => api.delete(`/audits/${a.id}`));
  };

  const all = audits || [];
  const pendingCount = all.filter((a) => a.payment_status === "pendiente_pago").length;
  const options = [{ value: "", label: "Todas", count: all.length }, { value: "pendiente_pago", label: "Pago pendiente", count: pendingCount }, { value: "autorizada", label: "Autorizadas", count: all.length - pendingCount }];
  const shown = all.filter((a) => (!filter || (filter === "pendiente_pago") === (a.payment_status === "pendiente_pago")) && matches(query, a.owner_name, a.owner_email, a.condominium_name, a.district, a.period));

  return (
    <div data-testid="admin-authorizations">
      <InfoNote icon={ShieldCheck} testId="authorizations-info-banner">
        Las auditorías de los clientes quedan bloqueadas al crearse. Cuando confirmes el pago, autorízalas aquí para habilitar el análisis con IA.{" "}
        {pendingCount > 0 && <b data-testid="pending-authorizations-count">{pendingCount} auditoría(s) pendiente(s) de autorización.</b>}
      </InfoNote>
      <Section>
        <Toolbar>
          <ToolbarRow>
            <SearchInput value={query} onChange={setQuery} placeholder="Buscar por cliente, condominio o período…" testId="authorizations-search-input" />
            <ResultCount shown={shown.length} total={all.length} noun="auditoría(s)" />
          </ToolbarRow>
          <FilterChips options={options} value={filter} onChange={setFilter} testId="authorizations-filter" />
        </Toolbar>
        {!audits ? <LoadingState testId="authorizations-loading" /> : shown.length === 0 ? (
          <EmptyState icon={Building2} testId="empty-authorizations"
            title={all.length ? "Ninguna auditoría coincide" : "Aún no hay auditorías de clientes"}
            hint={all.length ? "Prueba con otra búsqueda o quita el filtro." : "Cuando crees una auditoría aparecerá aquí para autorizarla."} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="authorizations-table">
              <thead className={THEAD}>
                <tr>
                  <th className={TH}>Cliente</th>
                  <th className={TH}>Condominio</th>
                  <th className={`${TH} hidden md:table-cell`}>Período</th>
                  <th className={`${TH} hidden sm:table-cell`}>Docs</th>
                  <th className={`${TH} hidden sm:table-cell`}>Estado</th>
                  <th className={TH}>Pago</th>
                  <th className={`${TH} text-right`}>Acción</th>
                </tr>
              </thead>
              <tbody>{shown.map((a) => <AuthRow key={a.id} a={a} acting={acting} onAct={act} onRemove={removeAudit} />)}</tbody>
            </table>
          </div>
        )}
      </Section>
    </div>
  );
};
