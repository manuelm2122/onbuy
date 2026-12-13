import { useEffect, useState } from "react";
import { Wand2 } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api, formatApiErrorDetail } from "@/lib/api";

const EMPTY = {
  code: "", description: "", discount_type: "percent", value: 10, bonus_credits: 0, applies_to: "all",
  max_uses: "", max_uses_per_user: 1, starts_at: "", expires_at: "", first_purchase_only: false,
  allowed_emails: "", featured: false, banner_text: "", active: true,
};

const fieldCls = "mt-1 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors bg-white";
const labelCls = "text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold";

const Field = ({ label, hint, children, className = "" }) => (
  <div className={className}>
    <label className={labelCls}>{label}</label>
    {children}
    {hint && <p className="text-[10px] text-slate-400 mt-1">{hint}</p>}
  </div>
);

const Check = ({ label, hint, checked, onChange, testid }) => (
  <label className="flex items-start gap-2.5 cursor-pointer">
    <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} data-testid={testid} className="mt-0.5 w-4 h-4 accent-[#0284C7]" />
    <span className="text-xs text-slate-700">
      <b className="text-[#0F172A]">{label}</b>
      {hint && <span className="block text-[11px] text-slate-400">{hint}</span>}
    </span>
  </label>
);

export const CouponFormDialog = ({ open, onOpenChange, coupon, onSaved }) => {
  const [f, setF] = useState(EMPTY);
  const [saving, setSaving] = useState(false);
  const editing = !!coupon?.id;
  const set = (k, v) => setF((prev) => ({ ...prev, [k]: v }));

  useEffect(() => {
    if (open) setF(coupon ? { ...EMPTY, ...coupon, max_uses: coupon.max_uses ?? "", starts_at: coupon.starts_at || "", expires_at: coupon.expires_at || "" } : EMPTY);
  }, [open, coupon]);

  const generate = async () => {
    const { data } = await api.get("/admin/coupons/generate-code");
    set("code", data.code);
  };

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    const payload = {
      code: f.code, description: f.description, discount_type: f.discount_type, applies_to: f.applies_to,
      value: parseFloat(f.value) || 0,
      bonus_credits: parseInt(f.bonus_credits, 10) || 0,
      max_uses: parseInt(f.max_uses, 10) || null,
      max_uses_per_user: Math.max(0, parseInt(f.max_uses_per_user, 10) || 0),
      starts_at: f.starts_at || null, expires_at: f.expires_at || null,
      first_purchase_only: f.first_purchase_only, allowed_emails: f.allowed_emails,
      featured: f.featured, banner_text: f.banner_text, active: f.active,
    };
    try {
      if (editing) await api.put(`/admin/coupons/${coupon.id}`, payload);
      else await api.post("/admin/coupons", payload);
      toast.success(editing ? "Cupón actualizado" : "Cupón creado");
      onOpenChange(false);
      onSaved();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-2xl max-h-[90dvh] overflow-y-auto" data-testid="coupon-form-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">{editing ? `Editar cupón ${coupon.code}` : "Nuevo cupón"}</DialogTitle>
          <DialogDescription>Se aplica al pago de la asesoría legal y contable (PayPal y depósito o transferencia).</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="grid sm:grid-cols-2 gap-4 mt-2">
          <Field label="Código *" hint="3 a 24 caracteres: letras, números, - o _">
            <div className="flex gap-2">
              <input required value={f.code} onChange={(e) => set("code", e.target.value.toUpperCase())} data-testid="coupon-form-code" className={`${fieldCls} font-mono tracking-widest`} placeholder="VERANO20" />
              <button type="button" onClick={generate} data-testid="coupon-form-generate" title="Generar código al azar" className="mt-1 shrink-0 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-500 px-3 transition-colors">
                <Wand2 size={15} />
              </button>
            </div>
          </Field>
          <Field label="Nota interna">
            <input value={f.description} onChange={(e) => set("description", e.target.value)} data-testid="coupon-form-description" className={fieldCls} placeholder="Campaña, canal o cliente" />
          </Field>
          <Field label="Tipo de descuento">
            <select value={f.discount_type} onChange={(e) => set("discount_type", e.target.value)} data-testid="coupon-form-type" className={fieldCls}>
              <option value="percent">Porcentaje (%)</option>
              <option value="fixed">Monto fijo (US$)</option>
            </select>
          </Field>
          <Field label={f.discount_type === "percent" ? "Descuento (%)" : "Descuento (US$)"} hint="100% o un monto igual al precio = activación gratuita. 0 = solo créditos de regalo.">
            <input type="number" min="0" step="0.01" value={f.value} onChange={(e) => set("value", e.target.value)} data-testid="coupon-form-value" className={fieldCls} />
          </Field>
          <Field label="Créditos de regalo" hint="Se suman a los créditos del paquete comprado.">
            <input type="number" min="0" value={f.bonus_credits} onChange={(e) => set("bonus_credits", e.target.value)} data-testid="coupon-form-bonus" className={fieldCls} />
          </Field>
          <Field label="Válido para">
            <select value={f.applies_to} onChange={(e) => set("applies_to", e.target.value)} data-testid="coupon-form-applies" className={fieldCls}>
              <option value="all">Cualquier compra</option>
              <option value="chat">Solo habilitar un chat</option>
              <option value="extra">Solo créditos adicionales</option>
            </select>
          </Field>
          <Field label="Usos totales" hint="Vacío = sin límite.">
            <input type="number" min="1" value={f.max_uses} onChange={(e) => set("max_uses", e.target.value)} data-testid="coupon-form-max-uses" className={fieldCls} placeholder="Sin límite" />
          </Field>
          <Field label="Usos por cliente" hint="0 = sin límite por cliente.">
            <input type="number" min="0" value={f.max_uses_per_user} onChange={(e) => set("max_uses_per_user", e.target.value)} data-testid="coupon-form-per-user" className={fieldCls} />
          </Field>
          <Field label="Válido desde" hint="Vacío = desde ahora.">
            <input type="date" value={f.starts_at} onChange={(e) => set("starts_at", e.target.value)} data-testid="coupon-form-starts" className={fieldCls} />
          </Field>
          <Field label="Vence el" hint="Incluye ese día completo (hora de Lima). Vacío = no vence.">
            <input type="date" value={f.expires_at} onChange={(e) => set("expires_at", e.target.value)} data-testid="coupon-form-expires" className={fieldCls} />
          </Field>
          <Field label="Solo para estos correos" hint="Separados por coma. Vacío = cualquier cliente." className="sm:col-span-2">
            <textarea rows={2} value={f.allowed_emails} onChange={(e) => set("allowed_emails", e.target.value)} data-testid="coupon-form-emails" className={`${fieldCls} resize-none`} placeholder="cliente@correo.com, otro@correo.com" />
          </Field>
          <div className="sm:col-span-2 grid sm:grid-cols-3 gap-4 border-t border-slate-100 pt-4">
            <Check label="Activo" hint="Desmárcalo para pausarlo." checked={f.active} onChange={(v) => set("active", v)} testid="coupon-form-active" />
            <Check label="Solo primera compra" hint="Clientes sin pagos previos." checked={f.first_purchase_only} onChange={(v) => set("first_purchase_only", v)} testid="coupon-form-first" />
            <Check label="Anunciar en la web" hint="Banner público con el código." checked={f.featured} onChange={(v) => set("featured", v)} testid="coupon-form-featured" />
          </div>
          {f.featured && (
            <Field label="Texto del banner" hint="Opcional. Si lo dejas vacío se anuncia el descuento automáticamente." className="sm:col-span-2">
              <input value={f.banner_text} onChange={(e) => set("banner_text", e.target.value)} maxLength={120} data-testid="coupon-form-banner" className={fieldCls} placeholder="Ej.: Semana del consumidor: 20% en tu asesoría legal" />
            </Field>
          )}
          <button type="submit" disabled={saving} data-testid="coupon-form-submit" className="sm:col-span-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors">
            {saving ? "Guardando…" : editing ? "Guardar cambios" : "Crear cupón"}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  );
};
