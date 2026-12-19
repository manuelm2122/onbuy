import { useEffect, useState } from "react";
import { Minus, Plus } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api, formatApiErrorDetail } from "@/lib/api";

const fieldCls = "mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white";
const labelCls = "text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold";
const fmt = (iso) => new Date(iso).toLocaleString("es-PE", { dateStyle: "short", timeStyle: "short" });

const History = ({ rows }) => (
  <div className="mt-5 border-t border-slate-100 pt-4" data-testid="credit-history">
    <p className={labelCls}>Ajustes anteriores</p>
    {rows.length === 0 ? <p className="text-xs text-slate-400 mt-2" data-testid="credit-history-empty">Sin ajustes manuales todavía.</p> : (
      <ul className="mt-2 space-y-2 max-h-44 overflow-y-auto pr-1">
        {rows.map((r, i) => (
          <li key={i} className="text-xs border border-slate-200 rounded-md px-3 py-2" data-testid={`credit-history-row-${i}`}>
            <span className={`font-semibold ${r.delta > 0 ? "text-emerald-600" : "text-red-600"}`}>{r.delta > 0 ? "+" : ""}{r.delta}</span>
            <span className="text-slate-400"> · saldo {r.balance_after} · {fmt(r.created_at)} · {r.admin_email}</span>
            <p className="text-slate-600 mt-0.5 break-words">{r.reason}</p>
          </li>
        ))}
      </ul>
    )}
  </div>
);

export const CreditAdjustDialog = ({ target, onClose, onSaved }) => {
  const [sign, setSign] = useState(1);
  const [amount, setAmount] = useState("");
  const [reason, setReason] = useState("");
  const [info, setInfo] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!target) return;
    setSign(1); setAmount(""); setReason(""); setInfo(null);
    api.get(`/admin/users/${target.id}/credits`).then(({ data }) => setInfo(data)).catch(() => toast.error("No se pudo cargar el saldo"));
  }, [target]);

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const { data } = await api.post(`/admin/users/${target.id}/credits`, { delta: sign * (parseInt(amount, 10) || 0), reason });
      toast.success(data.message);
      onSaved();
      onClose();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setSaving(false);
    }
  };

  const modeCls = (active, color) => `flex-1 inline-flex items-center justify-center gap-1.5 py-2.5 text-sm font-semibold border transition-colors ${active ? color : "border-slate-300 text-slate-500 hover:border-slate-400"}`;

  return (
    <Dialog open={!!target} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md max-h-[90dvh] overflow-y-auto" data-testid="credit-adjust-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">Ajustar saldo</DialogTitle>
          <DialogDescription className="break-words">{target?.name} · {target?.email}</DialogDescription>
        </DialogHeader>
        <div className="bg-slate-50 border border-slate-200 rounded-md px-4 py-3 flex items-baseline justify-between">
          <span className={labelCls}>Saldo actual</span>
          <span className="font-heading text-2xl font-bold text-[#0F172A]" data-testid="credit-adjust-balance">{info ? info.credits_left : "…"}</span>
        </div>
        <form onSubmit={submit} className="space-y-4">
          <div className="flex gap-2">
            <button type="button" onClick={() => setSign(1)} data-testid="credit-adjust-add" className={modeCls(sign === 1, "border-emerald-500 bg-emerald-50 text-emerald-700")}><Plus size={14} /> Sumar</button>
            <button type="button" onClick={() => setSign(-1)} data-testid="credit-adjust-subtract" className={modeCls(sign === -1, "border-red-400 bg-red-50 text-red-700")}><Minus size={14} /> Restar</button>
          </div>
          <div>
            <label className={labelCls}>Créditos *</label>
            <input required type="number" min="1" max="100000" step="1" value={amount} onChange={(e) => setAmount(e.target.value)} data-testid="credit-adjust-amount" className={fieldCls} placeholder="Ej.: 200" />
          </div>
          <div>
            <label className={labelCls}>Motivo *</label>
            <textarea required minLength={3} maxLength={300} rows={2} value={reason} onChange={(e) => setReason(e.target.value)} data-testid="credit-adjust-reason" className={`${fieldCls} resize-none`} placeholder="Ej.: compensación por falla del chat" />
            <p className="text-[10px] text-slate-400 mt-1">Queda registrado con tu correo y la fecha. Sumar créditos no cuenta como compra.</p>
          </div>
          <button type="submit" disabled={saving} data-testid="credit-adjust-submit" className="w-full bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors">
            {saving ? "Guardando…" : sign === 1 ? "Sumar créditos" : "Restar créditos"}
          </button>
        </form>
        {info && <History rows={info.adjustments} />}
      </DialogContent>
    </Dialog>
  );
};
