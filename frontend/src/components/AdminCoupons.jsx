import { useEffect, useState, useCallback } from "react";
import { Ticket, Plus, Pencil, Trash2, Copy, CopyPlus, History, Megaphone, Loader2, Search } from "lucide-react";
import { toast } from "sonner";
import { Switch } from "@/components/ui/switch";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api, formatApiErrorDetail } from "@/lib/api";
import { CouponFormDialog } from "@/components/CouponFormDialog";

const STATUS = {
  activo: { label: "Activo", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  programado: { label: "Programado", cls: "bg-sky-50 text-sky-700 border-sky-200" },
  pausado: { label: "Pausado", cls: "bg-slate-100 text-slate-600 border-slate-200" },
  vencido: { label: "Vencido", cls: "bg-red-50 text-red-700 border-red-200" },
  agotado: { label: "Agotado", cls: "bg-orange-50 text-orange-700 border-orange-200" },
};
const APPLIES = { all: "Cualquier compra", chat: "Habilitar chat", extra: "Créditos adicionales" };
const usd = (v) => `US$ ${Number(v || 0).toFixed(2)}`;
const fmtDay = (iso) => (iso ? iso.split("-").reverse().join("/") : null);
const iconBtn = "p-1.5 text-slate-400 hover:text-[#0284C7] transition-colors";

const Stat = ({ label, value, testid }) => (
  <div className="bg-white border border-slate-200 p-5">
    <p className="text-[10px] tracking-[0.15em] uppercase text-slate-500 font-semibold">{label}</p>
    <p className="font-heading font-black text-2xl text-[#0F172A] mt-2" data-testid={testid}>{value}</p>
  </div>
);

const RedemptionsDialog = ({ coupon, onClose }) => {
  const [rows, setRows] = useState(null);
  useEffect(() => {
    if (!coupon) return;
    setRows(null);
    api.get(`/admin/coupons/${coupon.id}/redemptions`).then(({ data }) => setRows(data)).catch(() => setRows([]));
  }, [coupon]);
  return (
    <Dialog open={!!coupon} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-xl" data-testid="coupon-redemptions-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">Canjes de {coupon?.code}</DialogTitle>
          <DialogDescription>Pagos completados en los que se usó este cupón.</DialogDescription>
        </DialogHeader>
        <div className="max-h-[50vh] overflow-y-auto">
          {!rows ? (
            <div className="py-10 flex justify-center"><Loader2 className="animate-spin text-[#0284C7]" size={20} /></div>
          ) : rows.length === 0 ? (
            <p className="py-10 text-center text-xs text-slate-500" data-testid="coupon-redemptions-empty">Todavía nadie ha canjeado este cupón.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {rows.map((r) => (
                <li key={r.order_id} className="py-3 flex items-center justify-between gap-3 text-xs">
                  <div className="min-w-0">
                    <p className="font-semibold text-[#0F172A] truncate">{r.user_email}</p>
                    <p className="text-slate-400 truncate">{r.concept} · {new Date(r.created_at).toLocaleDateString("es-PE")} · {r.order_id}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className="font-semibold text-emerald-700">−{usd(r.discount_usd)}</p>
                    <p className="text-slate-400">pagó {usd(r.paid_usd)}</p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};

const CouponRow = ({ c, onToggle, onEdit, onDuplicate, onHistory, onDelete }) => {
  const meta = STATUS[c.status];
  const pct = c.max_uses ? Math.min(100, Math.round((c.uses / c.max_uses) * 100)) : 0;
  const copy = () => navigator.clipboard?.writeText(c.code).then(() => toast.success(`Código ${c.code} copiado`));
  return (
    <tr className="border-t border-slate-100 align-top" data-testid={`coupon-row-${c.code}`}>
      <td className="px-5 py-4">
        <button onClick={copy} title="Copiar código" className="inline-flex items-center gap-2 border border-dashed border-slate-400 hover:border-[#0284C7] px-2.5 py-1 font-mono font-bold tracking-widest text-xs text-[#0F172A] transition-colors">
          {c.code} <Copy size={11} className="text-slate-400" />
        </button>
        {c.featured && <p className="mt-1.5 inline-flex items-center gap-1 text-[10px] font-semibold text-amber-600"><Megaphone size={11} /> Anunciado en la web</p>}
        {c.description && <p className="text-[11px] text-slate-400 mt-1 max-w-[220px]">{c.description}</p>}
      </td>
      <td className="px-5 py-4 text-xs text-slate-700">
        <p className="font-semibold text-[#0F172A]">{c.label}</p>
        <p className="text-slate-400 mt-0.5">{APPLIES[c.applies_to]}{c.first_purchase_only ? " · primera compra" : ""}{c.allowed_emails ? " · correos específicos" : ""}</p>
      </td>
      <td className="px-5 py-4">
        <span className={`inline-flex text-[10px] font-semibold px-2.5 py-1 rounded-full border ${meta.cls}`} data-testid={`coupon-status-${c.code}`}>{meta.label}</span>
        <p className="text-[11px] text-slate-400 mt-1.5">
          {c.starts_at ? `Desde ${fmtDay(c.starts_at)}` : "Sin fecha de inicio"}<br />{c.expires_at ? `Vence ${fmtDay(c.expires_at)}` : "No vence"}
        </p>
      </td>
      <td className="px-5 py-4 text-xs text-slate-700 min-w-[130px]">
        <p className="font-semibold text-[#0F172A]" data-testid={`coupon-uses-${c.code}`}>{c.uses} {c.max_uses ? `de ${c.max_uses}` : "canjes"}</p>
        {c.max_uses && <div className="mt-1.5 h-1.5 bg-slate-100"><div className="h-full bg-[#0284C7]" style={{ width: `${pct}%` }} /></div>}
        <p className="text-[11px] text-slate-400 mt-1.5">{c.unique_users} cliente(s) · −{usd(c.discount_given_usd)}<br />Ventas: {usd(c.revenue_usd)}</p>
      </td>
      <td className="px-5 py-4">
        <div className="flex items-center justify-end gap-1">
          <Switch checked={c.active} onCheckedChange={(v) => onToggle(c, v)} data-testid={`coupon-toggle-${c.code}`} className="mr-2" />
          <button onClick={() => onHistory(c)} title="Ver canjes" data-testid={`coupon-history-${c.code}`} className={iconBtn}><History size={15} /></button>
          <button onClick={() => onEdit(c)} title="Editar" data-testid={`coupon-edit-${c.code}`} className={iconBtn}><Pencil size={15} /></button>
          <button onClick={() => onDuplicate(c)} title="Duplicar" data-testid={`coupon-duplicate-${c.code}`} className={iconBtn}><CopyPlus size={15} /></button>
          <button onClick={() => onDelete(c)} title="Eliminar" data-testid={`coupon-delete-${c.code}`} className="p-1.5 text-slate-400 hover:text-red-600 transition-colors"><Trash2 size={15} /></button>
        </div>
      </td>
    </tr>
  );
};

export const AdminCoupons = () => {
  const [coupons, setCoupons] = useState(null);
  const [form, setForm] = useState(null);
  const [history, setHistory] = useState(null);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("todos");

  const load = useCallback(() => {
    api.get("/admin/coupons").then(({ data }) => setCoupons(data)).catch(() => toast.error("No se pudieron cargar los cupones"));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const act = async (request) => {
    try {
      const { data } = await request;
      toast.success(data.message);
      load();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };

  const remove = (c) =>
    window.confirm(`¿Eliminar el cupón ${c.code}? Dejará de funcionar de inmediato. El historial de canjes se conserva.`) &&
    act(api.delete(`/admin/coupons/${c.id}`));

  const list = (coupons || []).filter(
    (c) => (status === "todos" || c.status === status) && `${c.code} ${c.description}`.toLowerCase().includes(query.toLowerCase())
  );
  const sum = (key) => (coupons || []).reduce((s, c) => s + (c[key] || 0), 0);

  return (
    <div data-testid="admin-coupons">
      <div className="bg-sky-50 border border-sky-200 p-5 flex flex-wrap items-start justify-between gap-4 mb-6">
        <div className="flex items-start gap-4">
          <Ticket className="text-[#0284C7] shrink-0 mt-0.5" size={22} strokeWidth={1.5} />
          <div>
            <h3 className="font-heading font-bold text-[#0F172A] text-sm">Cupones de descuento</h3>
            <p className="text-xs text-slate-600 leading-relaxed mt-1.5 max-w-2xl">
              Descuentos en porcentaje o monto fijo, créditos de regalo, límites de uso, vigencia, cupones privados por correo y
              anuncio en la web. El cliente los ingresa al pagar su asesoría. Un canje se cuenta cuando el pago se completa.
            </p>
          </div>
        </div>
        <button onClick={() => setForm({})} data-testid="coupon-new-btn" className="inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-4 py-2.5 rounded-full text-xs transition-colors">
          <Plus size={14} /> Nuevo cupón
        </button>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Stat label="Cupones activos" value={(coupons || []).filter((c) => c.status === "activo").length} testid="coupons-stat-active" />
        <Stat label="Canjes totales" value={sum("uses")} testid="coupons-stat-uses" />
        <Stat label="Descuento otorgado" value={usd(sum("discount_given_usd"))} testid="coupons-stat-discount" />
        <Stat label="Ventas con cupón" value={usd(sum("revenue_usd"))} testid="coupons-stat-revenue" />
      </div>

      <div className="flex flex-wrap gap-3 mb-4">
        <div className="relative flex-1 min-w-[200px]">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Buscar por código o nota" data-testid="coupons-search" className="w-full border border-slate-300 focus:border-[#0284C7] outline-none pl-9 pr-3 py-2.5 text-sm bg-white transition-colors" />
        </div>
        <select value={status} onChange={(e) => setStatus(e.target.value)} data-testid="coupons-status-filter" className="border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm bg-white">
          <option value="todos">Todos los estados</option>
          {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
        </select>
      </div>

      {!coupons ? (
        <div className="bg-white border border-slate-200 p-12 flex justify-center"><Loader2 className="animate-spin text-[#0284C7]" size={22} /></div>
      ) : list.length === 0 ? (
        <div className="bg-white border border-dashed border-slate-300 p-12 text-center" data-testid="coupons-empty">
          <Ticket className="mx-auto text-slate-300" size={36} strokeWidth={1.2} />
          <p className="text-sm text-slate-500 mt-3">{coupons.length ? "Ningún cupón coincide con el filtro." : "Aún no hay cupones. Crea el primero para tu próxima campaña."}</p>
        </div>
      ) : (
        <div className="bg-white border border-slate-200 overflow-x-auto">
          <table className="w-full text-sm" data-testid="coupons-table">
            <thead>
              <tr className="bg-[#0F172A] text-white text-left">
                {["Código", "Beneficio", "Estado y vigencia", "Uso", ""].map((h) => (
                  <th key={h} className="px-5 py-3.5 font-semibold text-xs tracking-wider uppercase">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {list.map((c) => (
                <CouponRow
                  key={c.id}
                  c={c}
                  onToggle={(x, v) => act(api.put(`/admin/coupons/${x.id}/active`, { active: v }))}
                  onEdit={setForm}
                  onDuplicate={(x) => setForm({ ...x, id: undefined, code: "", featured: false })}
                  onHistory={setHistory}
                  onDelete={remove}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}

      <CouponFormDialog open={!!form} onOpenChange={(o) => !o && setForm(null)} coupon={form?.code !== undefined ? form : null} onSaved={load} />
      <RedemptionsDialog coupon={history} onClose={() => setHistory(null)} />
    </div>
  );
};
