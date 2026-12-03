import { useEffect, useState, useCallback } from "react";
import { Users, Trash2, ShieldCheck, ReceiptText, Check } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { BillingSummary } from "@/components/BillingForm";

const money = (currency, v) => `${currency === "PEN" ? "S/" : "US$"} ${Number(v).toFixed(2)}`;

const PendingInvoice = ({ inv, onIssued }) => (
  <div className="mt-2 bg-amber-50 border border-amber-200 p-3 max-w-md" data-testid={`pending-invoice-${inv.id}`}>
    <p className="flex items-center gap-1.5 text-xs font-semibold text-amber-800">
      <ReceiptText size={13} className="shrink-0" /> {inv.billing.doc_type === "factura" ? "Factura" : "Boleta"} pendiente de emitir
    </p>
    <p className="text-[11px] text-amber-800 mt-1 break-words">
      {money(inv.currency, inv.amount)} · {inv.method === "manual" ? "Transferencia" : "PayPal"} · {inv.order_id}
      {inv.concept ? ` · ${inv.concept}` : ""}
    </p>
    <div className="mt-1.5"><BillingSummary billing={inv.billing} /></div>
    <button
      onClick={() => onIssued(inv)}
      data-testid={`invoice-issued-btn-${inv.id}`}
      className="mt-2 inline-flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors"
    >
      <Check size={12} /> Marcar como emitida
    </button>
  </div>
);

export const AdminUsers = () => {
  const [users, setUsers] = useState(null);
  const [acting, setActing] = useState(null);

  const load = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/users");
      setUsers(data);
    } catch {
      toast.error("No se pudieron cargar los clientes");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const removeUser = async (id, name) => {
    if (!window.confirm(`¿Eliminar al cliente "${name}" junto con TODOS sus casos de asesoría (mensajes y archivos), auditorías y documentos? Los registros de pago se conservan. Esta acción es irreversible.`)) return;
    setActing(id);
    try {
      const { data } = await api.delete(`/admin/users/${id}`);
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

  const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString("es-PE") : "—");

  return (
    <div>
      <div className="bg-sky-50 border border-sky-200 p-5 flex items-start gap-4 mb-6" data-testid="users-info-banner">
        <Users className="text-[#0284C7] shrink-0 mt-0.5" size={22} strokeWidth={1.5} />
        <div>
          <h3 className="font-heading font-bold text-[#0F172A] text-sm">Administración de clientes</h3>
          <p className="text-xs text-slate-600 leading-relaxed mt-1.5">
            Todos los usuarios registrados en la plataforma. Al eliminar un cliente se borran también
            sus casos de asesoría (mensajes, archivos y registros), auditorías y documentos. Los registros
            de pago se conservan. Las cuentas de administrador no pueden eliminarse.
          </p>
        </div>
      </div>

      {!users ? (
        <div className="bg-white border border-slate-200 p-12 flex justify-center">
          <div className="w-6 h-6 border-2 border-[#0284C7] border-t-transparent rounded-full animate-spin" />
        </div>
      ) : (
        <div className="bg-white border border-slate-200 overflow-x-auto">
          <table className="w-full text-sm" data-testid="admin-users-table">
            <thead>
              <tr className="bg-[#0F172A] text-white text-left">
                <th className="px-5 py-3.5 font-semibold text-xs tracking-wider uppercase">Cliente</th>
                <th className="px-5 py-3.5 font-semibold text-xs tracking-wider uppercase">Rol</th>
                <th className="px-5 py-3.5 font-semibold text-xs tracking-wider uppercase hidden md:table-cell">Registro</th>
                <th className="px-5 py-3.5 font-semibold text-xs tracking-wider uppercase hidden sm:table-cell">Casos</th>
                <th className="px-5 py-3.5 font-semibold text-xs tracking-wider uppercase hidden sm:table-cell">Auditorías</th>
                <th className="px-5 py-3.5 font-semibold text-xs tracking-wider uppercase hidden sm:table-cell">Docs</th>
                <th className="px-5 py-3.5 font-semibold text-xs tracking-wider uppercase text-right">Acción</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-t border-slate-100" data-testid={`user-row-${u.id}`}>
                  <td className="px-5 py-4">
                    <p className="font-semibold text-[#0F172A]">{u.name}</p>
                    <p className="text-xs text-slate-400">{u.email}</p>
                    {u.billing && (
                      <div className="mt-2" data-testid={`user-billing-${u.id}`}>
                        <p className="text-[10px] tracking-[0.12em] uppercase text-slate-400 font-semibold">Datos de facturación</p>
                        <BillingSummary billing={u.billing} />
                      </div>
                    )}
                    {u.pending_invoices.map((inv) => <PendingInvoice key={inv.id} inv={inv} onIssued={markIssued} />)}
                  </td>
                  <td className="px-5 py-4">
                    {u.role === "admin" ? (
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-1 rounded-full bg-[#0F172A] text-white">
                        <ShieldCheck size={11} /> Admin
                      </span>
                    ) : (
                      <span className="inline-flex text-[11px] font-semibold px-2.5 py-1 rounded-full bg-slate-100 text-slate-600">
                        Cliente
                      </span>
                    )}
                  </td>
                  <td className="px-5 py-4 text-slate-600 hidden md:table-cell">{fmtDate(u.created_at)}</td>
                  <td className="px-5 py-4 text-slate-600 hidden sm:table-cell" data-testid={`user-case-count-${u.id}`}>{u.case_count}</td>
                  <td className="px-5 py-4 text-slate-600 hidden sm:table-cell">{u.audit_count}</td>
                  <td className="px-5 py-4 text-slate-600 hidden sm:table-cell">{u.document_count}</td>
                  <td className="px-5 py-4 text-right">
                    <button
                      onClick={() => removeUser(u.id, u.name)}
                      disabled={u.role === "admin" || acting === u.id}
                      data-testid={`delete-user-btn-${u.id}`}
                      className="inline-flex items-center gap-1.5 border border-slate-300 hover:border-red-400 hover:text-red-600 disabled:opacity-40 disabled:cursor-not-allowed text-slate-500 font-semibold px-4 py-2 rounded-full text-xs transition-colors"
                    >
                      <Trash2 size={13} />
                      {acting === u.id ? "Eliminando…" : "Eliminar"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
