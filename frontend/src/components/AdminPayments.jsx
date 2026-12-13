import { useEffect, useState } from "react";
import { CreditCard, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { BillingSummary } from "@/components/BillingForm";
import { confirmDialog } from "@/components/panel/confirm";
import { CARD, EmptyState, FilterChips, LoadingState, Pill, ResultCount, SearchInput, Section, TD, TH, THEAD, TR, Toolbar, ToolbarRow, matches, useParamFilter } from "@/components/panel/kit";

const fmtDate = (iso) =>
  iso ? new Date(iso).toLocaleString("es-PE", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "—";

const STATUS_META = {
  completed: { label: "Pagado", plural: "Pagados", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  pending_manual: { label: "Por aprobar", plural: "Por aprobar", cls: "bg-orange-50 text-orange-700 border-orange-200" },
  created: { label: "Sin completar", plural: "Sin completar", cls: "bg-amber-50 text-amber-700 border-amber-200" },
  rejected: { label: "Rechazado", plural: "Rechazados", cls: "bg-slate-100 text-slate-600 border-slate-200" },
};
const PLAN_LABELS = { small: "Pequeño", medium: "Mediano-grande", chat: "Chat", extra: "Créditos adicionales", consulting: "Consulta" };

const Stat = ({ label, value, testId, accent }) => (
  <div className={`${CARD} p-5`} data-testid={testId}>
    <p className="text-[10px] tracking-[0.2em] uppercase text-slate-500 font-semibold">{label}</p>
    <p className={`font-heading font-black text-2xl sm:text-3xl mt-1 ${accent ? "text-[#0284C7]" : "text-[#0F172A]"}`}>{value}</p>
  </div>
);

const PaymentRow = ({ p, onResolve }) => {
  const meta = STATUS_META[p.status] || STATUS_META.created;
  return (
    <tr className={TR} data-testid={`payment-row-${p.id}`}>
      <td className={`${TD} text-slate-600 whitespace-nowrap text-xs`}>{fmtDate(p.captured_at || p.created_at)}</td>
      <td className={TD}>
        <p className="text-[#0F172A] font-medium text-xs break-all">{p.user_email}</p>
        {p.payer_email && p.payer_email !== p.user_email && <p className="text-[10px] text-slate-400">PayPal: {p.payer_email}</p>}
        {p.billing && <div className="mt-1.5" data-testid={`payment-billing-${p.id}`}><BillingSummary billing={p.billing} /></div>}
      </td>
      <td className={`${TD} text-slate-600 hidden md:table-cell text-xs`}>{p.concept || "—"}</td>
      <td className={`${TD} text-slate-600 hidden sm:table-cell text-xs`}>{PLAN_LABELS[p.plan] || p.plan || "—"}</td>
      <td className={`${TD} whitespace-nowrap`}>
        <p className="font-semibold text-[#0F172A] text-xs">USD {Number(p.amount_usd || 0).toFixed(2)}</p>
        {p.coupon_code && (
          <p className="text-[10px] text-emerald-700 font-semibold" data-testid={`payment-coupon-${p.id}`}>Cupón {p.coupon_code} (−USD {Number(p.discount_usd || 0).toFixed(2)})</p>
        )}
        <p className="text-[10px] text-slate-400">
          S/ {Number(p.amount_pen || 0).toLocaleString("es-PE", { minimumFractionDigits: 2 })}
          {p.exchange_rate ? ` · T.C. ${(1 / p.exchange_rate).toFixed(3)}` : ""}
        </p>
      </td>
      <td className={TD}>
        <Pill className={meta.cls}>{meta.label}</Pill>
        {p.paypal_mode === "sandbox" && <span className="block text-[9px] text-amber-600 mt-1">sandbox</span>}
        {p.method === "manual" && (
          <span className="block text-[10px] text-slate-500 mt-1" data-testid={`payment-manual-info-${p.id}`}>
            Depósito/transf. · {p.currency === "PEN" ? "S/" : "US$"} {Number(p.amount).toFixed(2)}
          </span>
        )}
        {p.status === "pending_manual" && (
          <span className="flex gap-2 mt-2">
            <button onClick={() => onResolve(p, "approve")} data-testid={`payment-approve-${p.id}`} className="bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-semibold px-3 py-1.5 rounded-full transition-colors">Aprobar</button>
            <button onClick={() => onResolve(p, "reject")} data-testid={`payment-reject-${p.id}`} className="border border-slate-300 hover:border-red-400 hover:text-red-600 text-slate-600 text-[11px] font-semibold px-3 py-1.5 rounded-full transition-colors">Rechazar</button>
          </span>
        )}
      </td>
      <td className={`${TD} hidden lg:table-cell`}>
        <p className="font-mono text-[10px] text-slate-500">{p.capture_id || "—"}</p>
        <p className="font-mono text-[9px] text-slate-400">Orden: {p.order_id}</p>
      </td>
    </tr>
  );
};

export const AdminPayments = () => {
  const [payments, setPayments] = useState(null);
  const [loading, setLoading] = useState(false);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useParamFilter("");

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/payments");
      setPayments(data);
    } catch {
      toast.error("No se pudo cargar el historial de pagos");
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => { load(); }, []);

  const resolve = async (p, action) => {
    const approve = action === "approve";
    const ok = await confirmDialog({
      title: approve ? "¿Aprobar este pago?" : "¿Rechazar este pago?",
      description: `Pago ${p.order_id} de ${p.user_email}. ${approve ? "Se habilitará el servicio del cliente de inmediato." : "El cliente no recibirá el servicio por esta solicitud."}`,
      confirmLabel: approve ? "Aprobar pago" : "Rechazar pago",
      danger: !approve,
    });
    if (!ok) return;
    try {
      const { data } = await api.post(`/payments/manual/${p.id}/${action}`);
      toast.success(data.message);
      load();
      window.dispatchEvent(new Event("invoices-changed"));
    } catch (err) {
      toast.error(err.response?.data?.detail || "No se pudo procesar");
    }
  };

  if (payments === null) return <Section><LoadingState testId="payments-loading" text="Cargando historial de pagos…" /></Section>;

  const completed = payments.filter((p) => p.status === "completed");
  const totalUsd = completed.reduce((s, p) => s + (p.amount_usd || 0), 0);
  const totalPen = completed.reduce((s, p) => s + (p.amount_pen || 0), 0);
  const options = [{ value: "", label: "Todos", count: payments.length },
    ...Object.entries(STATUS_META).map(([value, m]) => ({ value, label: m.plural, count: payments.filter((p) => p.status === value).length }))];
  const shown = payments.filter((p) => (!status || p.status === status) && matches(query, p.user_email, p.payer_email, p.order_id, p.capture_id, p.concept, p.coupon_code));

  return (
    <div data-testid="admin-payments">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        <Stat label="Pagos completados" value={completed.length} testId="payments-stat-count" />
        <Stat label="Total cobrado (USD)" value={`$ ${totalUsd.toLocaleString("en-US", { minimumFractionDigits: 2 })}`} testId="payments-stat-usd" accent />
        <Stat label="Equivalente (S/)" value={`S/ ${totalPen.toLocaleString("es-PE", { minimumFractionDigits: 2 })}`} testId="payments-stat-pen" />
      </div>
      <Section>
        <Toolbar>
          <ToolbarRow>
            <SearchInput value={query} onChange={setQuery} placeholder="Buscar por correo, orden, concepto o cupón…" testId="payments-search-input" />
            <ResultCount shown={shown.length} total={payments.length} noun="pago(s)" />
            <button onClick={load} disabled={loading} data-testid="payments-refresh-btn" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-[#0284C7] transition-colors disabled:opacity-50 shrink-0">
              <RefreshCw size={13} className={loading ? "animate-spin" : ""} /> Actualizar
            </button>
          </ToolbarRow>
          <FilterChips options={options} value={status} onChange={setStatus} testId="payments-filter" />
        </Toolbar>
        {shown.length === 0 ? (
          <EmptyState icon={CreditCard} testId="payments-empty"
            title={payments.length ? "Ningún pago coincide" : "Aún no hay pagos registrados"}
            hint={payments.length ? "Prueba con otra búsqueda o quita el filtro." : "Cuando un cliente pague con PayPal o registre una transferencia aparecerá aquí."} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="payments-table">
              <thead className={THEAD}>
                <tr>
                  <th className={TH}>Fecha</th>
                  <th className={TH}>Cliente</th>
                  <th className={`${TH} hidden md:table-cell`}>Concepto</th>
                  <th className={`${TH} hidden sm:table-cell`}>Plan</th>
                  <th className={TH}>Monto</th>
                  <th className={TH}>Estado</th>
                  <th className={`${TH} hidden lg:table-cell`}>ID transacción</th>
                </tr>
              </thead>
              <tbody>{shown.map((p) => <PaymentRow key={p.id} p={p} onResolve={resolve} />)}</tbody>
            </table>
          </div>
        )}
      </Section>
    </div>
  );
};
