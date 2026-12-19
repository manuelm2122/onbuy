import { useEffect, useState, useCallback, useRef } from "react";
import { PayPalScriptProvider, PayPalButtons } from "@paypal/react-paypal-js";
import { toast } from "sonner";
import { Scale, Landmark, CreditCard, MessageCircle, Clock, Gift } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api, formatApiErrorDetail } from "@/lib/api";
import { CreditsGuide } from "@/components/CreditsGuide";
import { CouponBox } from "@/components/CouponBox";
import { usePromo, COUPON_KEY } from "@/components/PromoBanner";
import { BillingForm, billingErrors, billingLines, cleanBilling } from "@/components/BillingForm";

const money = (currency, v) => `${currency === "PEN" ? "S/" : "US$"} ${Number(v).toFixed(2)}`;

const CasePaymentDialog = ({ item, open, onOpenChange, onPaid }) => {
  const [offer, setOffer] = useState(null);
  const [error, setError] = useState(null);
  const [method, setMethod] = useState("paypal");
  const [currency, setCurrency] = useState("PEN");
  const [requesting, setRequesting] = useState(false);
  const [couponError, setCouponError] = useState(null);
  const [billing, setBilling] = useState(null);
  const [showBillingErrors, setShowBillingErrors] = useState(false);
  const billingRef = useRef(null);
  billingRef.current = billing;
  const promo = usePromo();

  const load = useCallback(async (code = "", silent = false) => {
    setError(null);
    setCouponError(null);
    try {
      const { data } = await api.get(`/payments/case-offer/${item.id}`, { params: code ? { coupon: code } : {} });
      setOffer(data);
      setBilling((prev) => prev || data.billing);
      if (data.coupon) localStorage.setItem(COUPON_KEY, data.coupon.code);
      if (!data.paypal_client_id || data.pending_manual) setMethod("manual");
      return true;
    } catch (err) {
      const msg = formatApiErrorDetail(err.response?.data?.detail) || "Pagos no disponibles";
      if (!code) setError(msg);
      else if (!silent) setCouponError(msg);
      return false;
    }
  }, [item.id]);

  useEffect(() => {
    if (!open) return;
    const saved = localStorage.getItem(COUPON_KEY) || "";
    load(saved, true).then((ok) => {
      if (!ok && saved) {
        localStorage.removeItem(COUPON_KEY);
        load();
      }
    });
  }, [open, load]);

  const coupon = offer?.coupon?.code || "";

  const removeCoupon = () => {
    localStorage.removeItem(COUPON_KEY);
    load();
  };

  const finish = (message) => {
    localStorage.removeItem(COUPON_KEY);
    toast.success(message);
    onOpenChange(false);
    onPaid?.();
  };

  const activateFree = async () => {
    setRequesting(true);
    try {
      const { data } = await api.post("/payments/free", { item_id: item.id, coupon });
      finish(data.message);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setRequesting(false);
    }
  };

  const createOrder = useCallback(async () => {
    const { data } = await api.post("/payments/create-order", { item_type: "case", item_id: item.id, coupon: coupon || null, billing: cleanBilling(billingRef.current) });
    return data.order_id;
  }, [item.id, coupon]);

  const onApprove = useCallback(
    async (data) => {
      try {
        const res = await api.post(`/payments/capture/${data.orderID}`);
        localStorage.removeItem(COUPON_KEY);
        toast.success(res.data.message);
        onOpenChange(false);
        onPaid?.();
      } catch (err) {
        toast.error(formatApiErrorDetail(err.response?.data?.detail) || "No se pudo confirmar el pago");
      }
    },
    [onOpenChange, onPaid]
  );

  const requestManual = async () => {
    if (!billingOk) {
      setShowBillingErrors(true);
      toast.error("Completa tus datos para el comprobante");
      return;
    }
    setRequesting(true);
    try {
      const { data } = await api.post("/payments/manual", { item_id: item.id, currency, coupon: coupon || null, billing: cleanBilling(billing) });
      localStorage.removeItem(COUPON_KEY);
      toast.success(data.message);
      load();
      onPaid?.();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setRequesting(false);
    }
  };

  const extra = offer?.plan === "extra";
  const pending = offer?.pending_manual;
  const free = !!offer?.coupon && offer.amount_usd <= 0;
  const manualAmount = offer ? (currency === "PEN" ? offer.amount_pen : offer.amount_usd) : 0;
  const billingOk = !!billing && Object.keys(billingErrors(billing)).length === 0;
  const waBilling = pending ? pending.billing : billingOk ? cleanBilling(billing) : null;
  const waText = [
    pending
      ? `Hola, realicé el pago de ${money(pending.currency, pending.amount)} por créditos de asesoría legal y contable. Referencia: ${pending.reference}.\nAdjunto la constancia de pago y solicito la activación de mi pedido.`
      : "Hola, quiero comprar créditos de asesoría legal y contable por depósito o transferencia.",
    waBilling && `Datos para el comprobante:\n${billingLines(waBilling).map(([k, v]) => `• ${k}: ${v}`).join("\n")}`,
  ].filter(Boolean).join("\n\n");
  const methodBtn = (key, Icon, text) => (
    <button
      type="button"
      onClick={() => setMethod(key)}
      data-testid={`pay-method-${key}`}
      className={`flex items-center justify-center gap-2 p-3 border text-xs font-semibold transition-colors ${method === key ? "border-[#0284C7] bg-sky-50 text-[#0284C7]" : "border-slate-200 text-slate-600 hover:border-slate-300"}`}
    >
      <Icon size={15} /> {text}
    </button>
  );

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md max-h-[90dvh] overflow-y-auto" data-testid="payment-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading">{extra ? "Agrega más créditos" : "Compra tus créditos"}</DialogTitle>
          <DialogDescription>
            {extra ? "Se suman a tu saldo y sirven para todos tus casos." : "Los créditos quedan en tu saldo y los usas en todos tus casos, hasta agotarlos."}
          </DialogDescription>
        </DialogHeader>

        {error ? (
          <p className="text-sm text-red-600 bg-red-50 border border-red-200 p-4" data-testid="payment-error">{error}</p>
        ) : !offer ? (
          <p className="text-slate-400 text-xs">Calculando…</p>
        ) : (
          <div className="space-y-5">
            <div className="flex items-start gap-3 bg-sky-50 border border-sky-200 p-4" data-testid="payment-quote">
              <Scale size={18} className="text-[#0284C7] shrink-0 mt-0.5" strokeWidth={1.5} />
              <div className="flex-1">
                <p className="text-sm font-semibold text-[#0F172A]" data-testid="payment-credits">
                  {extra ? `${offer.credits} créditos adicionales` : `${offer.credits} créditos para todos tus casos`}
                </p>
                <p className="text-xs text-slate-600 mt-1">Trabajas con los modelos de IA más avanzados del mercado, siempre actualizados. Incluye almacenamiento y cruce de tus archivos, seguimiento del caso, instrucciones paso a paso, redacción de escritos guardados en tu biblioteca e informe final en PDF, más las herramientas del expediente sin gastar créditos: calculadoras, plazos con recordatorios, verificación de citas, checklist, cuaderno de hechos, pagos y deudas, expediente foliado y descarga en ZIP.</p>
                {offer.coupon?.discount_usd > 0 && (
                  <p className="mt-2 text-xs text-slate-500" data-testid="payment-list-price">
                    Precio normal: <s>US$ {offer.coupon.list_amount_usd.toFixed(2)}</s>
                    <span className="ml-2 inline-block bg-emerald-600 text-white font-bold px-2 py-0.5 rounded-full text-[10px]">
                      −{Math.round((offer.coupon.discount_usd / offer.coupon.list_amount_usd) * 100)}%
                    </span>
                  </p>
                )}
                <p className={`mt-2 font-heading font-black text-xl ${offer.coupon ? "text-emerald-600" : "text-[#0284C7]"}`} data-testid="payment-total-usd">
                  {free ? "GRATIS" : `US$ ${offer.amount_usd.toFixed(2)}`}
                  {!free && <span className="text-xs font-normal text-slate-500 ml-2">≈ S/ {offer.amount_pen.toFixed(2)} (T.C. {offer.rate_pen_per_usd.toFixed(3)})</span>}
                </p>
              </div>
            </div>

            {!pending && (
              <CouponBox
                applied={offer.coupon}
                promo={promo}
                error={couponError}
                onApply={(code) => load(code)}
                onRemove={removeCoupon}
              />
            )}

            {free && !pending && (
              <button
                type="button"
                onClick={activateFree}
                disabled={requesting}
                data-testid="coupon-free-activate-btn"
                className="w-full inline-flex items-center justify-center gap-2 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-60 text-white font-semibold py-3.5 rounded-full text-sm transition-colors"
              >
                <Gift size={17} /> {requesting ? "Activando…" : "Activar gratis con mi cupón"}
              </button>
            )}

            <details className="border border-slate-200 p-4" data-testid="payment-credits-details">
              <summary className="text-xs font-semibold text-[#0F172A] cursor-pointer">¿Cómo se gastan los créditos?</summary>
              <div className="mt-3"><CreditsGuide guide={offer.credit_guide} /></div>
            </details>

            {pending ? (
              <div className="bg-amber-50 border border-amber-200 p-4" data-testid="payment-pending-manual">
                <p className="flex items-center gap-2 text-sm font-semibold text-amber-800"><Clock size={15} /> Pago en verificación</p>
                <p className="text-xs text-amber-800 mt-2 leading-relaxed">
                  Registramos tu solicitud por {money(pending.currency, pending.amount)} (referencia <b>{pending.reference}</b>).
                  Los créditos se sumarán a tu saldo cuando confirmemos el abono. Envíanos el comprobante por WhatsApp para agilizarlo.
                </p>
              </div>
            ) : free ? null : (
              <div className="grid grid-cols-2 gap-3">
                {offer.paypal_client_id && methodBtn("paypal", CreditCard, "PayPal o tarjeta")}
                {methodBtn("manual", Landmark, "Depósito o transferencia")}
              </div>
            )}

            {!pending && !free && billing && (
              <BillingForm value={billing} onChange={setBilling} showErrors={showBillingErrors} />
            )}

            {!pending && !free && method === "paypal" && offer.paypal_client_id && (
              <div data-testid="paypal-buttons-container">
                {!billingOk && (
                  <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 p-3 mb-3" data-testid="paypal-billing-required">
                    Completa tus datos para el comprobante y se habilitará el pago con PayPal.
                  </p>
                )}
                <PayPalScriptProvider options={{ clientId: offer.paypal_client_id, currency: "USD", intent: "capture", locale: "es_ES" }}>
                  <PayPalButtons
                    forceReRender={[offer.amount_usd, coupon, billingOk]}
                    disabled={!billingOk}
                    style={{ layout: "vertical", shape: "pill", label: "pay" }}
                    createOrder={createOrder}
                    onApprove={onApprove}
                    onError={() => toast.error("PayPal reportó un error. Intenta nuevamente.")}
                  />
                </PayPalScriptProvider>
                <p className="text-[11px] text-slate-400 mt-2">
                  Se cobra en dólares y los créditos se suman a tu saldo al instante.{" "}
                  {offer.paypal_mode === "sandbox" && <b className="text-amber-600">Modo de prueba (sandbox) activo.</b>}
                </p>
              </div>
            )}

            {!pending && !free && method === "manual" && (
              <div className="space-y-4" data-testid="manual-payment-panel">
                <div className="grid grid-cols-2 gap-3">
                  {["PEN", "USD"].map((c) => (
                    <button
                      key={c}
                      type="button"
                      onClick={() => setCurrency(c)}
                      data-testid={`manual-currency-${c}`}
                      className={`p-3 border text-left transition-colors ${currency === c ? "border-[#0284C7] bg-sky-50" : "border-slate-200 hover:border-slate-300"}`}
                    >
                      <p className="text-[10px] uppercase tracking-wide text-slate-500">{c === "PEN" ? "Soles" : "Dólares"}</p>
                      <p className="font-heading font-bold text-[#0F172A]">{money(c, c === "PEN" ? offer.amount_pen : offer.amount_usd)}</p>
                    </button>
                  ))}
                </div>
                <div className="bg-slate-50 border border-slate-200 p-4 text-xs text-slate-700 leading-relaxed whitespace-pre-wrap" data-testid="manual-bank-account">
                  <p className="font-semibold text-[#0F172A] mb-1">Abona {money(currency, manualAmount)} a:</p>
                  {currency === "PEN" ? offer.bank_account_pen : offer.bank_account_usd}
                </div>
                <button
                  type="button"
                  onClick={requestManual}
                  disabled={requesting}
                  data-testid="manual-request-btn"
                  className="w-full bg-[#0F172A] hover:bg-slate-800 disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors"
                >
                  {requesting ? "Registrando…" : "Ya hice el pago — solicitar habilitación"}
                </button>
                <p className="text-[11px] text-slate-400">El equipo verifica el abono y suma los créditos a tu saldo manualmente.</p>
              </div>
            )}

            {(pending || (method === "manual" && !free)) && offer.whatsapp_number && (
              <a
                href={`https://wa.me/${offer.whatsapp_number}?text=${encodeURIComponent(waText)}`}
                target="_blank"
                rel="noopener noreferrer"
                data-testid="manual-whatsapp-link"
                className="w-full inline-flex items-center justify-center gap-2 bg-[#25D366] hover:bg-[#1EBE5A] text-white font-semibold py-3 rounded-full text-sm transition-colors"
              >
                <MessageCircle size={16} /> {pending ? "Enviar constancia y pedir activación por WhatsApp" : "Coordinar el pago por WhatsApp"}
              </a>
            )}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};

export const PaymentDialog = ({ itemType = "case", item, ...rest }) =>
  itemType === "case" && item ? <CasePaymentDialog item={item} {...rest} /> : null;
