import { useCallback, useEffect, useState } from "react";
import { Plus, Search, Link2, Calculator } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { STAGES, EMPTY_CLIENT, badgeCls } from "@/components/audits/auditMeta";
import { ClientDetail } from "@/components/audits/ClientDetail";
import { LinkRow, createIntakeLink } from "@/components/audits/IntakeLinks";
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
  const chip = (active) => `px-3 py-1.5 rounded-full text-xs font-semibold border transition-colors ${active ? "bg-[#0F172A] text-white border-[#0F172A]" : "bg-white text-slate-600 border-slate-200 hover:border-[#0284C7]"}`;

  const openFollow = (f) => setOpen({ ...(clients || []).find((c) => c.id === f.client_id), followTemplate: f.template });

  return (
    <div className="space-y-6">
      <Followups data={follow} onOpen={openFollow} />
      <RatesDialog open={rates} onOpenChange={setRates} />
      <div className="bg-white border border-slate-200" data-testid="admin-audit-clients">
        <div className="p-4 sm:p-6 border-b border-slate-200 space-y-4">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <div>
              <h3 className="font-heading font-bold text-[#0F172A]">Clientes de auditoría</h3>
              <p className="text-xs text-slate-500 mt-1">{clients?.length ?? 0} cliente(s) · cada uno con su ficha, cotizaciones, auditorías y expediente</p>
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              <button onClick={() => setRates(true)} data-testid="audit-rates-btn" className="inline-flex items-center gap-2 border border-slate-300 text-slate-600 hover:border-[#0284C7] hover:text-[#0284C7] font-semibold px-4 py-2.5 rounded-full text-sm transition-colors">
                <Calculator size={15} /> Tarifario
              </button>
              <button onClick={newProspectLink} data-testid="prospect-link-new-btn" className="inline-flex items-center gap-2 border border-[#0284C7] text-[#0284C7] hover:bg-sky-50 font-semibold px-4 py-2.5 rounded-full text-sm transition-colors">
                <Link2 size={15} /> Enlace para prospecto
              </button>
              <button onClick={() => setOpen(EMPTY_CLIENT)} data-testid="audit-client-new-btn" className="inline-flex items-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-5 py-2.5 rounded-full text-sm transition-colors">
                <Plus size={16} /> Nuevo cliente
              </button>
            </div>
          </div>
          <div className="relative">
            <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Buscar por nombre, DNI, RUC, condominio, correo o teléfono…" data-testid="audit-clients-search-input" className="w-full border border-slate-300 focus:border-[#0284C7] outline-none pl-9 pr-3 py-2.5 text-sm transition-colors" />
          </div>
          <div className="flex gap-2 flex-wrap" data-testid="audit-clients-stage-filter">
            <button onClick={() => setStage("")} data-testid="stage-filter-all" className={chip(!stage)}>Todos ({clients?.length ?? 0})</button>
            {Object.entries(STAGES).map(([k, v]) => (
              <button key={k} onClick={() => setStage(k)} data-testid={`stage-filter-${k}`} className={chip(stage === k)}>{v.label} ({counts[k] || 0})</button>
            ))}
          </div>
        </div>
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
          {clients && shown.length === 0 && <li className="p-10 text-center text-sm text-slate-500" data-testid="audit-clients-empty">No hay clientes que coincidan.</li>}
        </ul>
      </div>
      {prospectLinks.length > 0 && (
        <div className="bg-white border border-slate-200 p-4 sm:p-6" data-testid="prospect-links">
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
