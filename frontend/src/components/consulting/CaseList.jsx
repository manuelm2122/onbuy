import { Scale, Plus, Trash2, Loader2, FolderOpen, Lock, Coins } from "lucide-react";
import { STATUS_META, fmtDate } from "@/components/consulting/caseMeta";

const unpaidLabel = (c) => (c.pending_manual ? "Pago en verificación" : c.credits_left > 0 ? "Prueba gratis" : "Sin créditos");

const CaseItem = ({ c, active, isAdmin, onOpen, onDelete }) => (
  <div
    onClick={() => onOpen(c.id)}
    data-testid={`case-item-${c.id}`}
    className={`px-4 py-3.5 border-b border-slate-50 cursor-pointer transition-colors group ${
      active ? "bg-sky-50 border-l-2 border-l-[#0284C7]" : "hover:bg-slate-50"
    }`}
  >
    <div className="flex items-start justify-between gap-2">
      <p className="font-semibold text-[#0F172A] text-sm truncate min-w-0" title={c.title}>{c.title}</p>
      <button
        onClick={(e) => {
          e.stopPropagation();
          onDelete(c);
        }}
        data-testid={`delete-case-btn-${c.id}`}
        className="text-slate-300 hover:text-red-600 transition-colors shrink-0 p-1.5 -m-1.5"
        title="Eliminar caso"
        aria-label="Eliminar caso"
      >
        <Trash2 size={13} />
      </button>
    </div>
    <div className="flex items-center gap-2 mt-1.5 flex-wrap">
      <span className={`inline-flex text-[10px] font-semibold px-2 py-0.5 rounded-full border ${STATUS_META[c.status]?.cls || ""}`}>
        {STATUS_META[c.status]?.label || c.status}
      </span>
      {!c.is_admin_case && c.payment_status !== "autorizada" && (
        <span className="inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full border bg-orange-50 text-orange-700 border-orange-200" data-testid={`case-unpaid-badge-${c.id}`}>
          <Lock size={9} /> {unpaidLabel(c)}
        </span>
      )}
      <span className="text-[10px] text-slate-400">
        {c.message_count} msj · {fmtDate(c.updated_at)}
      </span>
    </div>
    {isAdmin && c.owner_email && (
      <p className="text-[10px] text-slate-400 mt-1 truncate">{c.is_admin_case ? "Caso interno" : c.owner_email}</p>
    )}
  </div>
);

const Balance = ({ cases }) => {
  const own = cases?.find((c) => !c.is_admin_case);
  if (!own) return null;
  return (
    <p className="px-4 py-2.5 border-b border-slate-100 bg-sky-50 text-xs text-slate-700 flex items-center gap-2" data-testid="credits-balance">
      <Coins size={14} className="text-[#0284C7] shrink-0" />
      <span><b className="text-[#0F172A]" data-testid="credits-balance-value">{own.credits_left}</b> créditos disponibles · sirven para todos los casos</span>
    </p>
  );
};

export const CaseList = ({ cases, selectedId, isAdmin, onOpen, onDelete, onNew, client }) => (
  <div className="bg-white border border-slate-200 flex flex-col lg:max-h-none lg:h-[calc(100dvh-3rem)] lg:min-h-[600px]">
    <div className="p-4 border-b border-slate-100 flex items-center justify-between">
      <h3 className="font-heading font-bold text-[#0F172A] text-sm flex items-center gap-2">
        <Scale size={16} className="text-[#0284C7]" /> {client ? "Casos del cliente" : isAdmin ? "Mis casos" : "Casos"}
      </h3>
      {onNew && <button
        onClick={onNew}
        data-testid="new-case-btn"
        className="inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-3.5 py-2 rounded-full text-xs transition-colors"
      >
        <Plus size={14} /> Nuevo caso
      </button>}
    </div>
    {(!isAdmin || client) && <Balance cases={cases} />}
    <div className="flex-1 overflow-y-auto" data-testid="cases-list">
      {!cases ? (
        <div className="p-8 flex justify-center">
          <Loader2 className="animate-spin text-[#0284C7]" size={20} />
        </div>
      ) : cases.length === 0 ? (
        <div className="p-8 text-center" data-testid="empty-cases">
          <FolderOpen className="mx-auto text-slate-300" size={32} strokeWidth={1.2} />
          <p className="text-xs text-slate-500 mt-3">
            {client ? "Este cliente todavía no tiene casos." : "Crea tu primer caso para conversar con el consultor IA (abogado civil, penal y contador)."}
          </p>
        </div>
      ) : (
        cases.map((c) => (
          <CaseItem key={c.id} c={c} active={selectedId === c.id} isAdmin={isAdmin} onOpen={onOpen} onDelete={onDelete} />
        ))
      )}
    </div>
  </div>
);
