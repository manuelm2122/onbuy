import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Building2, CheckCircle2, ChevronRight, Clock, FileText } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { StatusBadge } from "@/components/panel/badges";

export const AdminOverview = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [audits, setAudits] = useState([]);

  useEffect(() => {
    Promise.all([api.get("/dashboard/stats"), api.get("/audits")])
      .then(([s, a]) => { setStats(s.data); setAudits(a.data); })
      .catch(() => toast.error("No se pudieron cargar los datos"));
  }, []);

  const cards = stats ? [
    { icon: Building2, label: "Auditorías totales", value: stats.total_audits },
    { icon: CheckCircle2, label: "Completadas", value: stats.completed },
    { icon: Clock, label: "En proceso", value: stats.pending },
    { icon: FileText, label: "Documentos subidos", value: stats.documents },
  ] : [];

  return (
    <>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((c) => (
          <div key={c.label} className="bg-white border border-slate-200 p-6" data-testid={`stat-card-${c.label.toLowerCase().replace(/ /g, "-")}`}>
            <c.icon className="text-[#0284C7]" size={24} strokeWidth={1.5} />
            <p className="font-heading font-black text-3xl text-[#0F172A] mt-4">{c.value}</p>
            <p className="text-xs text-slate-500 mt-1">{c.label}</p>
          </div>
        ))}
      </div>
      <div className="mt-10">
        <h2 className="font-heading font-bold text-lg text-[#0F172A] mb-4">Auditorías recientes</h2>
        {audits.length === 0 ? (
          <div className="bg-white border border-dashed border-slate-300 p-12 text-center" data-testid="empty-audits-message">
            <Building2 className="mx-auto text-slate-300" size={40} strokeWidth={1.2} />
            <p className="text-slate-500 text-sm mt-4">Aún no tienes auditorías. Créalas desde la sección Auditorías.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {audits.slice(0, 4).map((a) => (
              <div key={a.id} onClick={() => navigate(`/panel/auditoria/${a.id}`)} className="bg-white border border-slate-200 hover:border-[#0284C7] p-5 flex items-center justify-between cursor-pointer transition-colors group" data-testid={`recent-audit-${a.id}`}>
                <div>
                  <p className="font-semibold text-[#0F172A] text-sm">{a.condominium_name}</p>
                  <p className="text-xs text-slate-500 mt-1">{a.period} · {a.document_count} documento(s)</p>
                </div>
                <div className="flex items-center gap-4">
                  <StatusBadge status={a.status} />
                  <ChevronRight size={18} className="text-slate-300 group-hover:text-[#0284C7] transition-colors" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
};
