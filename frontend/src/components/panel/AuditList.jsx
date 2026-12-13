import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Building2, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { StatusBadge, PaymentBadge } from "@/components/panel/badges";

const th = "px-5 py-3.5 font-semibold text-xs tracking-wider uppercase";

export const AuditList = () => {
  const navigate = useNavigate();
  const [audits, setAudits] = useState(null);
  const load = useCallback(() => api.get("/audits").then(({ data }) => setAudits(data)).catch(() => toast.error("No se pudieron cargar los datos")), []);

  useEffect(() => { load(); }, [load]);

  const remove = async (id, e) => {
    e.stopPropagation();
    if (!window.confirm("¿Eliminar esta auditoría y todos sus documentos?")) return;
    try {
      await api.delete(`/audits/${id}`);
      toast.success("Auditoría eliminada");
      load();
    } catch {
      toast.error("No se pudo eliminar");
    }
  };

  if (!audits) return null;
  if (audits.length === 0)
    return (
      <div className="bg-white border border-dashed border-slate-300 p-12 text-center">
        <Building2 className="mx-auto text-slate-300" size={40} strokeWidth={1.2} />
        <p className="text-slate-500 text-sm mt-4">No hay auditorías registradas todavía.</p>
      </div>
    );
  return (
    <div className="bg-white border border-slate-200 overflow-x-auto">
      <table className="w-full text-sm" data-testid="audits-table">
        <thead>
          <tr className="bg-[#0F172A] text-white text-left">
            <th className={th}>Condominio</th>
            <th className={`${th} hidden md:table-cell`}>Período</th>
            <th className={`${th} hidden sm:table-cell`}>Docs</th>
            <th className={th}>Estado</th>
            <th className={`${th} hidden lg:table-cell`}>Pago</th>
            <th className="px-5 py-3.5"></th>
          </tr>
        </thead>
        <tbody>
          {audits.map((a) => (
            <tr key={a.id} onClick={() => navigate(`/panel/auditoria/${a.id}`)} className="border-t border-slate-100 hover:bg-sky-50/50 cursor-pointer transition-colors" data-testid={`audit-row-${a.id}`}>
              <td className="px-5 py-4">
                <p className="font-semibold text-[#0F172A]">{a.condominium_name}</p>
                <p className="text-xs text-slate-400">{a.district || a.address || ""}</p>
              </td>
              <td className="px-5 py-4 text-slate-600 hidden md:table-cell">{a.period}</td>
              <td className="px-5 py-4 text-slate-600 hidden sm:table-cell">{a.document_count}</td>
              <td className="px-5 py-4"><StatusBadge status={a.status} /></td>
              <td className="px-5 py-4 hidden lg:table-cell"><PaymentBadge paymentStatus={a.payment_status} /></td>
              <td className="px-5 py-4 text-right">
                <button onClick={(e) => remove(a.id, e)} data-testid={`delete-audit-btn-${a.id}`} className="text-slate-400 hover:text-red-600 transition-colors p-1" title="Eliminar"><Trash2 size={16} /></button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
