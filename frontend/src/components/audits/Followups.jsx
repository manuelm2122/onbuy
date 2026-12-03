import { useEffect, useState } from "react";
import { BellRing, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { inputCls, labelCls } from "@/components/audits/auditMeta";

export const Followups = ({ data, onOpen }) => {
  if (!data?.items.length) return null;
  return (
    <div className="bg-white border border-amber-300 p-4 sm:p-6" data-testid="audit-followups">
      <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><BellRing size={17} className="text-amber-600" /> Seguimientos pendientes ({data.items.length})</h3>
      <p className="text-xs text-slate-500 mt-1">Se calculan solos. Un recordatorio vuelve a aparecer {data.days} días después del último mensaje que abriste para ese cliente.</p>
      <ul className="mt-3 divide-y divide-slate-200">
        {data.items.map((f) => (
          <li key={`${f.client_id}-${f.kind}`}>
            <button type="button" onClick={() => onOpen(f)} data-testid={`followup-${f.kind}-${f.client_id}`} className="w-full text-left py-3 flex items-center justify-between gap-3 hover:bg-slate-50 transition-colors">
              <span className="min-w-0">
                <span className="block text-sm font-semibold text-[#0F172A] truncate">{f.client_name}{f.company_name ? ` · ${f.company_name}` : ""}</span>
                <span className="block text-xs text-slate-600">{f.text}</span>
              </span>
              <span className="shrink-0 text-[11px] font-semibold text-amber-700">{f.days <= 0 ? "hoy" : `hace ${f.days} día${f.days === 1 ? "" : "s"}`}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
};

export const RatesDialog = ({ open, onOpenChange }) => {
  const [tiers, setTiers] = useState([]);
  useEffect(() => {
    if (open) api.get("/admin/audit-tools/rates").then(({ data }) => setTiers(data.tiers)).catch(() => toast.error("No se pudo cargar el tarifario"));
  }, [open]);
  const set = (i, k, v) => setTiers(tiers.map((t, x) => (x === i ? { ...t, [k]: v } : t)));
  const save = async (e) => {
    e.preventDefault();
    try {
      await api.put("/admin/audit-tools/rates", { tiers: tiers.map((t) => ({ up_to: Number(t.up_to), price: Number(t.price) })) });
      toast.success("Tarifario guardado");
      onOpenChange(false);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md" data-testid="rates-dialog">
        <DialogHeader>
          <DialogTitle>Tarifario de auditorías</DialogTitle>
          <DialogDescription>Precio en soles con IGV incluido por cada año auditado, según el número de unidades. Se usa para sugerir el precio al crear una cotización; siempre puedes cambiarlo.</DialogDescription>
        </DialogHeader>
        <form onSubmit={save} className="space-y-3">
          <div className="grid grid-cols-[1fr_1fr_auto] gap-2 items-end">
            <span className={labelCls}>Hasta (unidades)</span><span className={labelCls}>Precio por año (S/)</span><span />
            {tiers.map((t, i) => (
              <div key={i} className="contents">
                <input required type="number" min="1" value={t.up_to} onChange={(e) => set(i, "up_to", e.target.value)} data-testid={`rate-up-to-${i}`} className={`${inputCls} mt-0`} />
                <input required type="number" min="0.01" step="0.01" value={t.price} onChange={(e) => set(i, "price", e.target.value)} data-testid={`rate-price-${i}`} className={`${inputCls} mt-0`} />
                <button type="button" disabled={tiers.length === 1} onClick={() => setTiers(tiers.filter((_, x) => x !== i))} data-testid={`rate-remove-${i}`} className="p-2.5 text-slate-400 hover:text-red-600 disabled:opacity-30 transition-colors" title="Quitar tramo"><Trash2 size={15} /></button>
              </div>
            ))}
          </div>
          <button type="button" onClick={() => setTiers([...tiers, { up_to: "", price: "" }])} data-testid="rate-add-btn" className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0284C7] hover:text-[#0EA5E9] transition-colors"><Plus size={14} /> Agregar tramo</button>
          <p className="text-xs text-slate-500">Por encima del último tramo no se sugiere precio: se cotiza a medida.</p>
          <button type="submit" data-testid="rates-save-btn" className="w-full bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold py-3 rounded-full text-sm transition-colors">Guardar tarifario</button>
        </form>
      </DialogContent>
    </Dialog>
  );
};
