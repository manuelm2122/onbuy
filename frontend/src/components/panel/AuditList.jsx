import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Building2, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { StatusBadge, PaymentBadge, STATUS_META } from "@/components/panel/badges";
import { confirmDialog } from "@/components/panel/confirm";
import { EmptyState, FilterChips, ICON_BTN_DANGER, LoadingState, ResultCount, SearchInput, Section, TD, TH, THEAD, Toolbar, ToolbarRow, matches } from "@/components/panel/kit";

export const AuditList = () => {
  const navigate = useNavigate();
  const [audits, setAudits] = useState(null);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const load = useCallback(() => api.get("/audits").then(({ data }) => setAudits(data)).catch(() => toast.error("No se pudieron cargar los datos")), []);

  useEffect(() => { load(); }, [load]);

  const remove = async (a, e) => {
    e.stopPropagation();
    const ok = await confirmDialog({ title: "¿Eliminar esta auditoría?", description: `"${a.condominium_name}" y todos sus documentos se borrarán de forma permanente.`, confirmLabel: "Eliminar auditoría" });
    if (!ok) return;
    try {
      await api.delete(`/audits/${a.id}`);
      toast.success("Auditoría eliminada");
      load();
    } catch {
      toast.error("No se pudo eliminar");
    }
  };

  const all = audits || [];
  const options = [{ value: "", label: "Todas", count: all.length },
    ...Object.entries(STATUS_META).map(([value, m]) => ({ value, label: m.label, count: all.filter((a) => a.status === value).length }))];
  const shown = all.filter((a) => (!status || a.status === status) && matches(query, a.condominium_name, a.district, a.address, a.period));

  return (
    <Section data-testid="audit-list">
      <Toolbar>
        <ToolbarRow>
          <SearchInput value={query} onChange={setQuery} placeholder="Buscar por condominio, distrito o período…" testId="audits-search-input" />
          <ResultCount shown={shown.length} total={all.length} noun="auditoría(s)" />
        </ToolbarRow>
        <FilterChips options={options} value={status} onChange={setStatus} testId="audits-filter" />
      </Toolbar>
      {!audits ? <LoadingState testId="audits-loading" /> : shown.length === 0 ? (
        <EmptyState icon={Building2} testId="audits-empty"
          title={all.length ? "Ninguna auditoría coincide" : "No hay auditorías registradas todavía"}
          hint={all.length ? "Prueba con otra búsqueda o quita el filtro." : "Crea la primera con el botón «Nueva auditoría»."} />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm" data-testid="audits-table">
            <thead className={THEAD}>
              <tr>
                <th className={TH}>Condominio</th>
                <th className={`${TH} hidden md:table-cell`}>Período</th>
                <th className={`${TH} hidden sm:table-cell`}>Docs</th>
                <th className={TH}>Estado</th>
                <th className={`${TH} hidden lg:table-cell`}>Pago</th>
                <th className={TH}></th>
              </tr>
            </thead>
            <tbody>
              {shown.map((a) => (
                <tr key={a.id} onClick={() => navigate(`/panel/auditoria/${a.id}`)} className="border-t border-slate-100 hover:bg-sky-50/50 cursor-pointer transition-colors" data-testid={`audit-row-${a.id}`}>
                  <td className={TD}>
                    <p className="font-semibold text-[#0F172A]">{a.condominium_name}</p>
                    <p className="text-xs text-slate-400">{a.district || a.address || ""}</p>
                  </td>
                  <td className={`${TD} text-slate-600 hidden md:table-cell`}>{a.period}</td>
                  <td className={`${TD} text-slate-600 hidden sm:table-cell`}>{a.document_count}</td>
                  <td className={TD}><StatusBadge status={a.status} /></td>
                  <td className={`${TD} hidden lg:table-cell`}><PaymentBadge paymentStatus={a.payment_status} /></td>
                  <td className={`${TD} text-right`}>
                    <button onClick={(e) => remove(a, e)} data-testid={`delete-audit-btn-${a.id}`} className={ICON_BTN_DANGER} title="Eliminar"><Trash2 size={16} /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Section>
  );
};
