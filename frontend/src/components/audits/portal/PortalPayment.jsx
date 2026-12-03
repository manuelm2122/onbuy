import { useState } from "react";
import { CheckCircle2, Clock, Loader2, MessageCircle } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { money } from "@/components/audits/auditMeta";

export const PortalPayment = ({ token, portal, onPortal }) => {
  const { payment, quote } = portal;
  const [busy, setBusy] = useState(false);
  const voucher = `Hola, soy ${portal.client_name}. Adjunto el voucher del pago de la cotización ${quote.number} (${money(quote.total)})${portal.company_name ? ` — ${portal.company_name}` : ""}.`;

  const report = async () => {
    setBusy(true);
    try {
      const { data } = await api.post(`/public/audit-intake/${token}/payment-reported`);
      onPortal(data.portal);
      toast.success("Gracias. Verificaremos tu pago.");
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setBusy(false);
    }
  };

  const { billing } = portal;
  const balance = billing.paid > 0 && (
    <p className="text-xs text-slate-600 mt-2" data-testid="portal-billing">
      Pagos registrados: <b className="text-[#0F172A]">{money(billing.paid)}</b> · Saldo pendiente: <b className="text-[#0F172A]">{money(billing.balance)}</b>
    </p>
  );
  if (payment.status === "aprobado")
    return (
      <div className="bg-emerald-50 border border-emerald-200 p-4" data-testid="portal-payment-approved">
        <p className="flex items-center gap-2 text-sm font-semibold text-emerald-700"><CheckCircle2 size={17} className="shrink-0" /> Pago confirmado. Ya puedes subir tus documentos.</p>
        {balance}
        {billing.paid > 0 && billing.balance > 0 && <p className="text-xs text-slate-600 mt-1 break-words">Cuenta para el saldo: {payment.bank_account}</p>}
      </div>
    );

  return (
    <div className="bg-white border border-slate-200 p-4 sm:p-8" data-testid="portal-payment">
      <h2 className="font-heading font-bold text-lg text-[#0F172A]">Instrucciones de pago</h2>
      <p className="text-sm text-slate-600 mt-2">Realiza el depósito o la transferencia según la forma de pago de tu cotización{quote.payment_terms ? `: ${quote.payment_terms}` : "."}</p>
      <div className="mt-4 bg-slate-50 border border-slate-200 p-4">
        <p className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">Cuenta para el pago (soles)</p>
        <p className="text-sm text-[#0F172A] font-medium mt-1 break-words" data-testid="portal-bank-account">{payment.bank_account}</p>
        <p className="text-xs text-slate-500 mt-2">Total de la cotización: <b className="text-[#0F172A]">{money(quote.total)}</b></p>
        {balance}
      </div>
      {payment.status === "reportado" && (
        <p className="mt-4 flex items-center gap-2 text-sm text-amber-800 bg-amber-50 border border-amber-200 p-3" data-testid="portal-payment-reported">
          <Clock size={16} className="shrink-0" /> Recibimos tu aviso. Estamos verificando el pago; te confirmaremos pronto.
        </p>
      )}
      <div className="mt-5 flex flex-col sm:flex-row gap-3">
        {payment.whatsapp_number && (
          <a href={`https://wa.me/${payment.whatsapp_number}?text=${encodeURIComponent(voucher)}`} target="_blank" rel="noopener noreferrer" data-testid="portal-voucher-whatsapp-link" className="inline-flex items-center justify-center gap-2 border border-[#25D366] text-[#128C4B] hover:bg-emerald-50 font-semibold px-6 py-3 rounded-full text-sm transition-colors">
            <MessageCircle size={16} /> Enviar voucher por WhatsApp
          </a>
        )}
        {payment.status === "pendiente" && (
          <button type="button" disabled={busy} onClick={report} data-testid="portal-paid-btn" className="inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold px-8 py-3 rounded-full text-sm transition-colors">
            {busy && <Loader2 size={16} className="animate-spin" />} He pagado
          </button>
        )}
      </div>
    </div>
  );
};
