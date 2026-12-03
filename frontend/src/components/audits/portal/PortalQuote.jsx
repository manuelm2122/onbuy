import { useState } from "react";
import { CheckCircle2, Download, Loader2, MessageCircle } from "lucide-react";
import { toast } from "sonner";
import { api, BACKEND_URL, formatApiErrorDetail } from "@/lib/api";
import { money, fmtDate } from "@/components/audits/auditMeta";

export const PortalQuote = ({ token, portal, onPortal }) => {
  const q = portal.quote;
  const [agree, setAgree] = useState(false);
  const [busy, setBusy] = useState(false);
  const accepted = q.status === "aceptada";
  const expired = q.status === "vencida";
  const wa = portal.payment.whatsapp_number;

  const accept = async () => {
    setBusy(true);
    try {
      const { data } = await api.post(`/public/audit-intake/${token}/quotes/${q.id}/accept`);
      onPortal(data.portal);
      toast.success("Cotización aceptada");
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="bg-white border border-slate-200 p-4 sm:p-8" data-testid="portal-quote">
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <h2 className="font-heading font-bold text-lg text-[#0F172A]">Cotización {q.number}</h2>
          <p className="text-xs text-slate-500 mt-1">Emitida el {fmtDate(q.created_at)} · válida hasta el {fmtDate(q.valid_until)}</p>
        </div>
        <a href={`${BACKEND_URL}/api/public/audit-intake/${token}/quotes/${q.id}/pdf`} data-testid="portal-quote-pdf-link" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0284C7] hover:text-[#0EA5E9] transition-colors">
          <Download size={14} /> Descargar PDF
        </a>
      </div>
      <ul className="mt-5 divide-y divide-slate-200 border-y border-slate-200">
        {q.items.map((it, i) => (
          <li key={i} className="py-3 flex justify-between gap-4 text-sm">
            <span className="min-w-0 text-slate-700">{it.description}</span>
            <span className="tabular-nums shrink-0 text-[#0F172A]">{money(it.amount)}</span>
          </li>
        ))}
      </ul>
      <dl className="mt-4 text-sm space-y-1 sm:max-w-xs sm:ml-auto text-slate-700">
        {q.discount > 0 && <div className="flex justify-between gap-3"><dt className="text-slate-500">Descuento</dt><dd className="tabular-nums">− {money(q.discount)}</dd></div>}
        <div className="flex justify-between gap-3"><dt className="text-slate-500">Valor de venta</dt><dd className="tabular-nums">{money(q.base)}</dd></div>
        <div className="flex justify-between gap-3"><dt className="text-slate-500">IGV (18 %)</dt><dd className="tabular-nums">{money(q.igv)}</dd></div>
        <div className="flex justify-between gap-3 font-bold text-[#0F172A] text-base pt-1"><dt>Total</dt><dd className="tabular-nums" data-testid="portal-quote-total">{money(q.total)}</dd></div>
      </dl>
      <div className="mt-5 text-sm text-slate-600 space-y-1.5">
        {q.delivery && <p><b className="text-[#0F172A]">Plazo de entrega:</b> {q.delivery}</p>}
        {q.payment_terms && <p><b className="text-[#0F172A]">Forma de pago:</b> {q.payment_terms}</p>}
        {q.notes && <p><b className="text-[#0F172A]">Observaciones:</b> {q.notes}</p>}
      </div>

      {accepted && (
        <p className="mt-6 flex items-center gap-2 text-sm font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 p-3" data-testid="portal-quote-accepted">
          <CheckCircle2 size={17} className="shrink-0" /> Aceptaste esta cotización{q.resolved_at ? ` el ${fmtDate(q.resolved_at)}` : ""}.
        </p>
      )}
      {expired && <p className="mt-6 text-sm text-amber-800 bg-amber-50 border border-amber-200 p-3" data-testid="portal-quote-expired">Esta cotización venció. Escríbenos y te enviamos una actualizada.</p>}
      {!accepted && !expired && (
        <div className="mt-6 border-t border-slate-200 pt-5 space-y-4">
          <label className="flex items-start gap-2.5 text-sm text-slate-700 cursor-pointer">
            <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} data-testid="portal-quote-agree-checkbox" className="mt-0.5 w-4 h-4 accent-[#0284C7]" />
            <span>He leído la cotización y acepto el precio, el plazo y la forma de pago.</span>
          </label>
          <button type="button" disabled={!agree || busy} onClick={accept} data-testid="portal-quote-accept-btn" className="w-full sm:w-auto inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white font-semibold px-10 py-3.5 rounded-full text-sm transition-colors">
            {busy && <Loader2 size={16} className="animate-spin" />} Aceptar cotización
          </button>
        </div>
      )}
      {!accepted && wa && (
        <a href={`https://wa.me/${wa}?text=${encodeURIComponent(`Hola, tengo una consulta sobre la cotización ${q.number}.`)}`} target="_blank" rel="noopener noreferrer" data-testid="portal-quote-question-link" className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-[#25D366] transition-colors">
          <MessageCircle size={14} /> Tengo una consulta
        </a>
      )}
    </div>
  );
};
