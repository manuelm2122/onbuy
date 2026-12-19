import { useEffect, useState, useCallback } from "react";
import { Users, Trash2, ShieldCheck, ReceiptText, Check, Coins } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { BillingSummary } from "@/components/BillingForm";
import { CreditAdjustDialog } from "@/components/CreditAdjustDialog";
import { confirmDialog } from "@/components/panel/confirm";
import { EmptyState, FilterChips, InfoNote, LoadingState, Pill, ResultCount, SearchInput, Section, TD, TH, THEAD, TR, Toolbar, ToolbarRow, matches, useParamFilter } from "@/components/panel/kit";

const money = (currency, v) => `${currency === "PEN" ? "S/" : "US$"} ${Number(v).toFixed(2)}`;
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString("es-PE") : "—");

const PendingInvoice = ({ inv, onIssued }) => (
  <div className="mt-2 bg-amber-50 border border-amber-200 rounded-md p-3 max-w-md" data-testid={`pending-invoice-${inv.id}`}>
    <p className="flex items-center gap-1.5 text-xs font-semibold text-amber-800">
      <ReceiptText size={13} className="shrink-0" /> {inv.billing.doc_type === "factura" ? "Factura" : "Boleta"} pendiente de emitir
    </p>
    <p className="text-[11px] text-amber-800 mt-1 break-words">
      {money(inv.currency, inv.amount)} · {inv.method === "manual" ? "Transferencia" : "PayPal"} · {inv.order_id}
      {inv.concept ? ` · ${inv.concept}` : ""}
    </p>
    <div className="mt-1.5"><BillingSummary billing={inv.billing} /></div>
    <button onClick={() => onIssued(inv)} data-testid={`invoice-issued-btn-${inv.id}`} className="mt-2 inline-flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors">
      <Check size={12} /> Marcar como emitida
    </button>
  </div>
);

const Balance = ({ u, onAdjust }) => (u.credits_left === null ? <span className="text-slate-400">—</span> : (
  <button onClick={() => onAdjust(u)} data-testid={`user-credits-btn-${u.id}`} title="Ajustar saldo"
    className="inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-700 font-semibold px-2.5 py-1.5 rounded-full text-xs transition-colors">
    <Coins size={13} className="shrink-0" /> <span data-testid={`user-credits-${u.id}`}>{u.credits_left}</span>
  </button>
));

const UserRow = ({ u, acting, onRemove, onIssued, onAdjust }) => (
  <tr className={TR} data-testid={`user-row-${u.id}`}>
    <td className={TD}>
      <p className="font-semibold text-[#0F172A]">{u.name}</p>
      <p className="text-xs text-slate-400 break-all">{u.email}</p>
      {u.billing && (
        <div className="mt-2" data-testid={`user-billing-${u.id}`}>
          <p className="text-[10px] tracking-[0.12em] uppercase text-slate-400 font-semibold">Datos de facturación</p>
          <BillingSummary billing={u.billing} />
        </div>
      )}
      {u.pending_invoices.map((inv) => <PendingInvoice key={inv.id} inv={inv} onIssued={onIssued} />)}
    </td>
    <td className={TD}>
      {u.role === "admin"
        ? <Pill className="bg-[#0F172A] text-white border-[#0F172A]"><ShieldCheck size={11} /> Admin</Pill>
        : <Pill className="bg-slate-100 text-slate-600 border-slate-200">Cliente</Pill>}
    </td>
    <td className={TD}>
      <Balance u={u} onAdjust={onAdjust} />
      {u.role !== "admin" && <p className="text-[10px] text-slate-400 mt-1">{u.paid ? "Con compra" : "Sin compra"}</p>}
    </td>
    <td className={`${TD} text-slate-600 hidden md:table-cell`}>{fmtDate(u.created_at)}</td>
    <td className={`${TD} text-slate-600 hidden sm:table-cell`} data-testid={`user-case-count-${u.id}`}>{u.case_count}</td>
    <td className={`${TD} text-slate-600 hidden sm:table-cell`}>{u.audit_count}</td>
    <td className={`${TD} text-slate-600 hidden sm:table-cell`}>{u.document_count}</td>
    <td className={`${TD} text-right`}>
      <button onClick={() => onRemove(u)} disabled={u.role === "admin" || acting === u.id} data-testid={`delete-user-btn-${u.id}`} title={u.role === "admin" ? "Las cuentas de administrador no se eliminan" : "Eliminar usuario"}
        className="inline-flex items-center gap-1.5 border border-slate-300 hover:border-red-400 hover:text-red-600 disabled:opacity-40 disabled:cursor-not-allowed text-slate-500 font-semibold px-3 py-2 rounded-full text-xs transition-colors">
        <Trash2 size={13} /> <span className="hidden sm:inline">{acting === u.id ? "Eliminando…" : "Eliminar"}</span>
      </button>
    </td>
  </tr>
);

export const AdminUsers = () => {
  const [users, setUsers] = useState(null);
  const [acting, setActing] = useState(null);
  const [adjusting, setAdjusting] = useState(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useParamFilter("");

  const load = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/users");
      setUsers(data);
    } catch {
      toast.error("No se pudieron cargar los usuarios");
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const removeUser = async (u) => {
    const ok = await confirmDialog({
      title: `¿Eliminar a ${u.name}?`,
      description: "Se borrarán también todos sus casos de asesoría (mensajes y archivos), auditorías y documentos. Los registros de pago se conservan. Esta acción es irreversible.",
      confirmLabel: "Eliminar usuario",
    });
    if (!ok) return;
    setActing(u.id);
    try {
      const { data } = await api.delete(`/admin/users/${u.id}`);
      toast.success(data.message);
      load();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setActing(null);
    }
  };

  const markIssued = async (inv) => {
    try {
      const { data } = await api.post(`/admin/payments/${inv.id}/invoice-issued`);
      toast.success(data.message);
      load();
      window.dispatchEvent(new Event("invoices-changed"));
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };

  const all = users || [];
  const tests = { "": () => true, cliente: (u) => u.role !== "admin", admin: (u) => u.role === "admin", invoices: (u) => u.pending_invoices.length > 0 };
  const options = [["", "Todos"], ["cliente", "Clientes"], ["admin", "Administradores"], ["invoices", "Con comprobante por emitir"]]
    .map(([value, label]) => ({ value, label, count: all.filter(tests[value]).length }));
  const shown = all.filter((u) => (tests[filter] || tests[""])(u) && matches(query, u.name, u.email, u.billing?.dni, u.billing?.ruc, u.billing?.business_name));

  return (
    <div data-testid="admin-users">
      <InfoNote icon={Users} testId="users-info-banner">
        Al eliminar un usuario se borran también sus casos de asesoría, auditorías y documentos. Los registros de pago se conservan.
        Las cuentas de administrador no pueden eliminarse.
      </InfoNote>
      <Section>
        <Toolbar>
          <ToolbarRow>
            <SearchInput value={query} onChange={setQuery} placeholder="Buscar por nombre, correo, DNI o RUC…" testId="users-search-input" />
            <ResultCount shown={shown.length} total={all.length} noun="usuario(s)" />
          </ToolbarRow>
          <FilterChips options={options} value={filter} onChange={setFilter} testId="users-filter" />
        </Toolbar>
        {!users ? <LoadingState testId="users-loading" /> : shown.length === 0 ? (
          <EmptyState icon={Users} title="Ningún usuario coincide" hint="Prueba con otra búsqueda o quita el filtro." testId="users-empty" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="admin-users-table">
              <thead className={THEAD}>
                <tr>
                  <th className={TH}>Usuario</th>
                  <th className={TH}>Rol</th>
                  <th className={TH}>Saldo</th>
                  <th className={`${TH} hidden md:table-cell`}>Registro</th>
                  <th className={`${TH} hidden sm:table-cell`}>Casos</th>
                  <th className={`${TH} hidden sm:table-cell`}>Auditorías</th>
                  <th className={`${TH} hidden sm:table-cell`}>Docs</th>
                  <th className={`${TH} text-right`}>Acción</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((u) => <UserRow key={u.id} u={u} acting={acting} onRemove={removeUser} onIssued={markIssued} onAdjust={setAdjusting} />)}
              </tbody>
            </table>
          </div>
        )}
      </Section>
      <CreditAdjustDialog target={adjusting} onClose={() => setAdjusting(null)} onSaved={load} />
    </div>
  );
};
