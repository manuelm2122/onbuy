import { CreditCard } from "lucide-react";
import { CreditsGuideButton } from "@/components/CreditsGuide";

const LOW_CREDITS = 150;

export const CaseCreditsBar = ({ selected, onPay }) => {
  const paid = selected.payment_status === "autorizada";
  const left = selected.credits_left ?? 0;
  const limit = selected.credits_limit ?? 0;
  const low = left <= LOW_CREDITS;
  const tone =
    left <= 0
      ? "bg-red-50 border-red-100 text-red-700"
      : low || !paid
        ? "bg-amber-50 border-amber-100 text-amber-800"
        : "bg-white border-slate-200 text-slate-600";
  const text = selected.pending_manual
    ? `Pago en verificación: sumaremos los créditos a tu saldo al confirmar el abono.${left > 0 ? ` Te quedan ${left} créditos.` : ""}`
    : !paid && left > 0
      ? `Prueba gratis: te quedan ${left} créditos para todos tus casos. Compra créditos para continuar sin límites.`
      : !paid
        ? "Tu prueba gratis terminó. Compra créditos para seguir consultando con el agente en todos tus casos."
        : left <= 0
          ? "Usaste todos tus créditos. Agrega un paquete adicional para continuar con tus casos."
          : low
            ? `Te quedan ${left} créditos en tu saldo. Agrega un paquete adicional para no interrumpir tus casos.`
            : `Saldo: ${left} créditos, para todos tus casos. Este caso ha usado ${selected.case_credits_used ?? 0}.`;
  const pct = limit > 0 ? Math.min(100, Math.round((left / limit) * 100)) : 0;

  return (
    <div className={`border-b shrink-0 px-3 py-2 sm:px-5 sm:py-3 flex items-center gap-x-3 gap-y-2 flex-wrap ${tone}`} data-testid="case-quota-bar">
      <div className="flex-1 min-w-[160px]">
        <p className="text-xs leading-relaxed" data-testid="case-quota-text">{text}</p>
        <div className="mt-1.5 flex items-center gap-x-3 gap-y-1 flex-wrap">
          <div className="h-1 w-20 sm:w-32 shrink-0 bg-slate-200 rounded-full overflow-hidden" data-testid="case-credits-progress">
            <div className={`h-full ${left <= 0 ? "bg-red-500" : low ? "bg-amber-500" : "bg-[#0284C7]"}`} style={{ width: `${pct}%` }} />
          </div>
          <CreditsGuideButton />
        </div>
      </div>
      {(!paid || low) && (
        <button
          onClick={onPay}
          data-testid={paid ? "case-recharge-btn" : "case-pay-btn"}
          className="shrink-0 inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-4 py-2 rounded-full text-xs transition-colors"
        >
          <CreditCard size={13} /> {selected.pending_manual ? "Ver estado del pago" : paid ? "Agregar créditos" : "Comprar créditos"}
        </button>
      )}
    </div>
  );
};
