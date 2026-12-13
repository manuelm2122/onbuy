import { useCallback, useEffect, useState } from "react";
import { Plus, Link2, Calculator, Users } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { STAGES, EMPTY_CLIENT, badgeCls } from "@/components/audits/auditMeta";
import { ClientDetail } from "@/components/audits/ClientDetail";
import { LinkRow, createIntakeLink } from "@/components/audits/IntakeLinks";
import { BTN_GHOST, BTN_PRIMARY, CARD, EmptyState, FilterChips, LoadingState, ResultCount, SearchInput } from "@/components/panel/kit";
import { Followups, RatesDialog } from "@/components/audits/Followups";

const SEARCH_KEYS = ["full_name", "company_name", "email", "dni", "company_ruc", "phone", "district"];
const norm = (v) => (v || "").toString().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

export const AdminAuditClients = ({ onOpenCase }) => {
  const [clients, setClients] = useState(null);
  const [links, setLinks] = useState([]);
  const [open, setOpen] = useState(null);
  const [query, setQuery] = useState("");
  const [stage, setStage] = useState("");
  const [follow, setFollow] = useState(null);
  const [rates, setRates] = useState(false);

  const load = useCallback(() => {
    api.get("/admin/audit-clients").then(({ data }) => setClients(data)).catch(() => toast.error("No se pudieron cargar los clientes"));
    api.get("/admin/audit-clients/links").then(({ data }) => setLinks(data)).catch(() => {});
    api.get("/admin/audit-tools/followups").then(({ data }) => setFollow(data)).catch(() => {});
  }, []);
  useEffect(() => { load(); }, [load]);

  if (open)
    return <ClientDetail key={open.id || "new"} clientId={open.id} initial={open} onBack={() => setOpen(null)} onChanged={load} onOpenCase={onOpenCase} />;

  const q = norm(query.trim());
  const shown = (clients || []).filter((c) => (!stage || c.status === stage) && (!q || SEARCH_KEYS.some((k) => norm(c[k]).includes(q))));
  const counts = (clients || []).reduce((acc, c) => ({ ...acc, [c.status]: (acc[c.status] || 0) + 1 }), {});
  const prospectLinks = links.filter((l) => !l.client_id && l.state === "pendiente");
  const newProspectLink = async () => (await createIntakeLink({})) && load();
  const stageOptions = [{ value: "", label: "Todos", count: clients?.length ?? 0 }, ...Object.entries(STAGES).map(([value, v]) => ({ value, label: v.label, count: counts[value] || 0 }))];

  const openFollow = (f) => setOpen({ ...(clients || []).find((c) => c.id === f.client_id), followTemplate: f.template });

  return (
    <div className="space-y-6">
      <Followups data={follow} onOpen={openFollow} />
      <RatesDialog open={rates} onOpenChange={setRates} />
      <div className={`${CARD} overflow-hidden`} data-testid="admin-audit-clients">
        <div className="p-4 sm:p-5 border-b border-slate-200 space-y-3">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <p className="text-xs text-slate-500">Cada cliente tiene su ficha, cotizaciones, auditorías y expediente.</p>
            <div className="flex items-center gap-2 flex-wrap">
              <button onClick={() => setRates(true)} data-testid="audit-rates-btn" className={BTN_GHOST}><Calculator size={15} /> Tarifario</button>
              <button onClick={newProspectLink} data-testid="prospect-link-new-btn" className={BTN_GHOST}><Link2 size={15} /> Enlace para prospecto</button>
              <button onClick={() => setOpen(EMPTY_CLIENT)} data-testid="audit-client-new-btn" className={BTN_PRIMARY}><Plus size={16} /> Nuevo cliente</button>
            </div>
          </div>
          <div className="flex flex-col sm:flex-row sm:items-center gap-3">
            <SearchInput value={query} onChange={setQuery} placeholder="Buscar por nombre, DNI, RUC, condominio, correo o teléfono…" testId="audit-clients-search-input" />
            <ResultCount shown={shown.length} total={clients?.length ?? 0} noun="cliente(s)" />
          </div>
          <FilterChips options={stageOptions} value={stage} onChange={setStage} testId="stage-filter" />
        </div>
        {!clients && <LoadingState testId="audit-clients-loading" />}
        <ul className="divide-y divide-slate-200">
          {shown.map((c) => (
            <li key={c.id}>
              <button onClick={() => setOpen(c)} data-testid={`audit-client-row-${c.id}`} className="w-full text-left px-4 sm:px-6 py-4 hover:bg-slate-50 transition-colors flex items-center justify-between gap-4">
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-[#0F172A] truncate">{c.full_name}{c.dni ? <span className="font-normal text-slate-400"> · DNI {c.dni}</span> : null}</p>
                  <p className="text-xs text-slate-500 truncate">{[c.company_name, c.email, c.phone].filter(Boolean).join(" · ") || "Sin datos de contacto"}</p>
                </div>
                <span className={`${badgeCls} ${STAGES[c.status]?.cls}`}>{STAGES[c.status]?.label || c.status}</span>
              </button>
            </li>
          ))}
        </ul>
        {clients && shown.length === 0 && (
          <EmptyState icon={Users} testId="audit-clients-empty"
            title={clients.length ? "Ningún cliente coincide" : "Aún no hay clientes de auditoría"}
            hint={clients.length ? "Prueba con otra búsqueda o quita el filtro." : "Crea el primero con «Nuevo cliente» o envía un enlace a un prospecto."} />
        )}
      </div>
      {prospectLinks.length > 0 && (
        <div className={`${CARD} p-4 sm:p-6`} data-testid="prospect-links">
          <h3 className="font-heading font-bold text-[#0F172A]">Enlaces para prospectos nuevos, pendientes de completar</h3>
          <p className="text-xs text-slate-500 mt-1">Cuando el prospecto complete sus datos, su ficha se crea sola en la etapa «Datos recibidos».</p>
          <ul className="mt-3 divide-y divide-slate-200">
            {prospectLinks.map((l) => <LinkRow key={l.id} link={l} onChanged={load} />)}
          </ul>
        </div>
      )}
    </div>
  );
};
