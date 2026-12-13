export const STATUS_META = {
  pendiente: { label: "Pendiente", cls: "bg-amber-50 text-amber-700 border-amber-200" },
  analizando: { label: "Analizando", cls: "bg-sky-50 text-sky-700 border-sky-200" },
  completada: { label: "Completada", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  error: { label: "Error", cls: "bg-red-50 text-red-700 border-red-200" },
};

export const StatusBadge = ({ status }) => {
  const meta = STATUS_META[status] || STATUS_META.pendiente;
  return (
    <span className={`inline-flex items-center text-xs font-semibold px-3 py-1 rounded-full border ${meta.cls}`} data-testid={`status-badge-${status}`}>
      {meta.label}
    </span>
  );
};

export const PAYMENT_META = {
  pendiente_pago: { label: "Pago pendiente", cls: "bg-orange-50 text-orange-700 border-orange-200" },
  autorizada: { label: "Autorizada", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
};

export const PaymentBadge = ({ paymentStatus }) => {
  const meta = PAYMENT_META[paymentStatus] || PAYMENT_META.pendiente_pago;
  return (
    <span className={`inline-flex items-center text-xs font-semibold px-3 py-1 rounded-full border whitespace-nowrap ${meta.cls}`} data-testid={`payment-badge-${paymentStatus}`}>
      {meta.label}
    </span>
  );
};
