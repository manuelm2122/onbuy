import { useCallback, useEffect, useState } from "react";
import { BookOpenCheck, Building2, CheckCircle2, ChevronRight, CreditCard, Mail, MessageSquare, ReceiptText, RefreshCw, Scale, Sparkles, TrendingDown, TrendingUp, UserPlus, Wallet } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { CARD, EmptyState, LoadingState } from "@/components/panel/kit";

const usd = (v) => `US$ ${Number(v || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

const ago = (iso) => {
  const mins = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
  if (mins < 1) return "ahora";
  if (mins < 60) return `hace ${mins} min`;
  if (mins < 1440) return `hace ${Math.round(mins / 60)} h`;
  if (mins < 43200) return `hace ${Math.round(mins / 1440)} d`;
  return new Date(iso).toLocaleDateString("es-PE", { day: "2-digit", month: "short", year: "numeric" });
};

const SalesDelta = ({ month, previous }) => {
  if (!previous.total_usd)
    return <p className="text-xs text-slate-500 mt-2" data-testid="overview-sales-delta">Sin ventas el mes anterior para comparar</p>;
  const pct = Math.round(((month.total_usd - previous.total_usd) / previous.total_usd) * 100);
  const up = pct >= 0;
  const Icon = up ? TrendingUp : TrendingDown;
  return (
    <p className="text-xs text-slate-500 mt-2 flex items-center gap-1.5 flex-wrap" data-testid="overview-sales-delta">
      <span className={`inline-flex items-center gap-1 font-bold ${up ? "text-emerald-700" : "text-red-600"}`}><Icon size={13} /> {up ? "+" : ""}{pct}%</span>
      frente a {usd(previous.total_usd)} del mes anterior
    </p>
  );
};

const StatCard = ({ icon: Icon, label, value, testId, onClick, children }) => (
  <button type="button" onClick={onClick} data-testid={testId} className={`${CARD} p-5 sm:p-6 text-left hover:border-[#0284C7] transition-colors group flex flex-col`}>
    <div className="flex items-center justify-between w-full">
      <span className="w-10 h-10 rounded-lg bg-sky-50 border border-sky-100 flex items-center justify-center"><Icon className="text-[#0284C7]" size={19} strokeWidth={1.75} /></span>
      <ChevronRight size={17} className="text-slate-300 group-hover:text-[#0284C7] transition-colors" />
    </div>
    <p className="text-[11px] tracking-[0.15em] uppercase text-slate-500 font-semibold mt-5">{label}</p>
    <p className="font-heading font-black text-3xl text-[#0F172A] mt-1" data-testid={`${testId}-value`}>{value}</p>
    {children}
  </button>
);

const ATTENTION = (a) => [
  { key: "payments", count: a.payments_pending, icon: CreditCard, tone: "amber", label: plural(a.payments_pending, "pago por aprobar", "pagos por aprobar"), hint: "Depósitos o transferencias que esperan tu revisión.", section: "pagos", filter: "pending_manual" },
  { key: "invoices", count: a.invoices_pending, icon: ReceiptText, tone: "amber", label: plural(a.invoices_pending, "boleta o factura por emitir", "boletas o facturas por emitir"), hint: "Pagos completados sin comprobante emitido.", section: "clientes", filter: "invoices" },
  { key: "complaints-overdue", count: a.complaints_overdue, icon: BookOpenCheck, tone: "red", label: plural(a.complaints_overdue, "reclamo vencido", "reclamos vencidos"), hint: "Superaron el plazo legal de 15 días hábiles.", section: "reclamos", filter: "pendiente" },
  { key: "complaints-soon", count: a.complaints_due_soon, icon: BookOpenCheck, tone: "amber", label: plural(a.complaints_due_soon, "reclamo por vencer", "reclamos por vencer"), hint: "Vencen en 5 días o menos.", section: "reclamos", filter: "pendiente" },
  { key: "contacts", count: a.contacts_unread, icon: MessageSquare, tone: "sky", label: plural(a.contacts_unread, "mensaje sin leer", "mensajes sin leer"), hint: "Consultas del formulario de contacto.", section: "mensajes", filter: "unread" },
  { key: "mail", count: a.mail_unread, icon: Mail, tone: "sky", label: plural(a.mail_unread, "correo sin leer", "correos sin leer"), hint: "Correos recibidos en la bandeja del panel.", section: "correos" },
].filter((i) => i.count > 0);

const TONES = { red: "bg-red-50 text-red-600 border-red-200", amber: "bg-amber-50 text-amber-700 border-amber-200", sky: "bg-sky-50 text-[#0284C7] border-sky-200" };
const ACTIVITY_ICONS = { pago: Wallet, caso: Scale, mensaje: MessageSquare, reclamo: BookOpenCheck, usuario: UserPlus };

const AttentionList = ({ items, onGo }) => (
  <section className={`${CARD} overflow-hidden`} data-testid="overview-attention">
    <header className="px-5 sm:px-6 py-4 border-b border-slate-200 flex items-center justify-between gap-3">
      <h2 className="font-heading font-bold text-lg text-[#0F172A]">Requiere tu atención</h2>
      {items.length > 0 && <span className="text-[11px] font-bold px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 border border-amber-200" data-testid="overview-attention-count">{items.length}</span>}
    </header>
    {items.length === 0 ? (
      <EmptyState icon={CheckCircle2} title="Todo al día" hint="No hay pagos por aprobar, comprobantes por emitir, mensajes sin leer ni reclamos por vencer." testId="overview-attention-empty" />
    ) : (
      <ul className="divide-y divide-slate-100">
        {items.map((i) => (
          <li key={i.key}>
            <button type="button" onClick={() => onGo(i.section, i.filter)} data-testid={`overview-attention-${i.key}`} className="w-full text-left px-5 sm:px-6 py-4 flex items-center gap-4 hover:bg-slate-50 transition-colors group">
              <span className={`w-10 h-10 shrink-0 rounded-lg border flex items-center justify-center ${TONES[i.tone]}`}><i.icon size={18} strokeWidth={1.75} /></span>
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-semibold text-[#0F172A]">{i.label}</span>
                <span className="block text-xs text-slate-500 mt-0.5">{i.hint}</span>
              </span>
              <ChevronRight size={17} className="shrink-0 text-slate-300 group-hover:text-[#0284C7] transition-colors" />
            </button>
          </li>
        ))}
      </ul>
    )}
  </section>
);

const ActivityList = ({ items, onGo }) => (
  <section className={`${CARD} overflow-hidden`} data-testid="overview-activity">
    <header className="px-5 sm:px-6 py-4 border-b border-slate-200">
      <h2 className="font-heading font-bold text-lg text-[#0F172A]">Actividad reciente</h2>
    </header>
    {items.length === 0 ? (
      <EmptyState icon={Building2} title="Aún no hay actividad" hint="Aquí verás pagos, casos nuevos, mensajes, reclamos y registros de usuarios." testId="overview-activity-empty" />
    ) : (
      <ul className="divide-y divide-slate-100">
        {items.map((a, i) => {
          const Icon = ACTIVITY_ICONS[a.type] || Building2;
          return (
            <li key={`${a.type}-${a.at}-${i}`}>
              <button type="button" onClick={() => onGo(a.section)} data-testid={`overview-activity-${i}`} className="w-full text-left px-5 sm:px-6 py-3.5 flex items-center gap-3 hover:bg-slate-50 transition-colors">
                <Icon size={16} strokeWidth={1.75} className="shrink-0 text-slate-400" />
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-medium text-[#0F172A] truncate">{a.title}</span>
                  <span className="block text-xs text-slate-500 truncate">{a.detail}</span>
                </span>
                <span className="shrink-0 text-[11px] text-slate-400">{ago(a.at)}</span>
              </button>
            </li>
          );
        })}
      </ul>
    )}
  </section>
);

const ReplyCuts = ({ cuts }) => (
  <section className={`${CARD} p-5 sm:p-6 flex flex-wrap items-center gap-x-8 gap-y-4`} data-testid="overview-reply-cuts">
    <div className="flex items-center gap-3 min-w-0 flex-1 basis-[260px]">
      <span className="w-10 h-10 shrink-0 rounded-lg bg-sky-50 border border-sky-100 flex items-center justify-center"><Sparkles className="text-[#0284C7]" size={19} strokeWidth={1.75} /></span>
      <div className="min-w-0">
        <h2 className="font-heading font-bold text-base text-[#0F172A]">Respuestas de la IA que se cortaron</h2>
        <p className="text-xs text-slate-500 mt-0.5">El sistema las continuó solo (chat e informe final). Cada continuación se cobra al cliente como parte de la respuesta.</p>
      </div>
    </div>
    {[
      ["month", "Este mes", cuts.month],
      ["month-incomplete", "Quedaron incompletas este mes", cuts.month_incomplete],
      ["total", "Histórico", cuts.total],
      ["total-incomplete", "Incompletas (histórico)", cuts.total_incomplete],
    ].map(([key, label, value]) => (
      <div key={key}>
        <p className={`font-heading font-black text-2xl ${key.endsWith("incomplete") && value > 0 ? "text-amber-600" : "text-[#0F172A]"}`} data-testid={`overview-reply-cuts-${key}`}>{value}</p>
        <p className="text-[11px] text-slate-500">{label}</p>
      </div>
    ))}
  </section>
);

export const AdminOverview = ({ onGo }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    api.get("/admin/overview").then((res) => setData(res.data)).catch(() => toast.error("No se pudo cargar el resumen")).finally(() => setLoading(false));
  }, []);
  useEffect(() => { load(); }, [load]);

  if (!data) return <div className={CARD}><LoadingState testId="overview-loading" text="Cargando resumen…" /></div>;
  const { sales, cases, audits, attention, activity, reply_cuts: cuts } = data;

  return (
    <div className="space-y-6" data-testid="admin-overview">
      <div className="flex justify-end -mt-2">
        <button type="button" onClick={load} disabled={loading} data-testid="overview-refresh-btn" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-[#0284C7] disabled:opacity-50 transition-colors">
          <RefreshCw size={13} className={loading ? "animate-spin" : ""} /> Actualizar
        </button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard icon={Wallet} label="Ventas del mes" value={usd(sales.month.total_usd)} testId="overview-sales" onClick={() => onGo("pagos")}>
          <p className="text-xs text-slate-500 mt-1">{plural(sales.month.count, "pago completado", "pagos completados")}</p>
          <SalesDelta month={sales.month} previous={sales.previous} />
        </StatCard>
        <StatCard icon={Scale} label="Casos activos" value={cases.active} testId="overview-cases" onClick={() => onGo("consultoria")}>
          <p className="text-xs text-slate-500 mt-1">{plural(cases.clients, "es de clientes", "son de clientes")}</p>
        </StatCard>
        <StatCard icon={Building2} label="Auditorías en curso" value={audits.in_progress} testId="overview-audits" onClick={() => onGo("auditorias")}>
          <p className="text-xs text-slate-500 mt-1">de {plural(audits.total, "auditoría registrada", "auditorías registradas")}</p>
        </StatCard>
      </div>
      {cuts && <ReplyCuts cuts={cuts} />}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 items-start">
        <AttentionList items={ATTENTION(attention)} onGo={onGo} />
        <ActivityList items={activity} onGo={onGo} />
      </div>
    </div>
  );
};
