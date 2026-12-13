import { useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { PanelSidebar } from "@/components/panel/PanelSidebar";
import { PanelTopbar } from "@/components/panel/PanelTopbar";
import { ConfirmHost } from "@/components/panel/confirm";
import { NewAuditDialog } from "@/components/panel/NewAuditDialog";
import { AdminOverview } from "@/components/panel/AdminOverview";
import { AuditList } from "@/components/panel/AuditList";
import { AuditSamples } from "@/components/panel/AuditSamples";
import { AUDIT_KEYS, AUDIT_TABS, findNav } from "@/components/panel/panelNav";
import { usePanelBadges } from "@/hooks/usePanelBadges";
import * as T from "@/components/adminTabs";

const AuditSubNav = ({ tab, onChange }) => (
  <div className="flex gap-2 flex-wrap mb-6" role="tablist" data-testid="audit-subnav">
    {AUDIT_TABS.map(([value, text, testid]) => (
      <button key={value} type="button" role="tab" aria-selected={tab === value} onClick={() => onChange(value)} data-testid={testid}
        className={`px-4 py-2 rounded-full text-xs font-semibold border transition-colors ${tab === value ? "bg-[#0284C7] text-white border-[#0284C7]" : "bg-white text-slate-600 border-slate-200 hover:border-[#0284C7] hover:text-[#0284C7]"}`}>
        {text}
      </button>
    ))}
  </div>
);

export const AdminPanel = () => {
  const [params, setParams] = useSearchParams();
  const requested = params.get("s") || "resumen";
  const nav = findNav(requested) || findNav("resumen");
  const section = findNav(requested) ? requested : "resumen";
  const badges = usePanelBadges();
  const [openCaseId, setOpenCaseId] = useState(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem("obs-sidebar") === "1");
  const dirty = useRef(false);

  const go = (key, filter) => {
    setMobileOpen(false);
    if (key === section) return;
    if (dirty.current && !window.confirm("Tienes cambios sin guardar en Configuración. ¿Salir sin guardarlos?")) return;
    dirty.current = false;
    setParams(filter ? { s: key, f: filter } : { s: key });
    window.scrollTo(0, 0);
  };
  const toggleCollapse = () => setCollapsed((c) => { localStorage.setItem("obs-sidebar", c ? "0" : "1"); return !c; });
  const isAudit = AUDIT_KEYS.includes(section);

  return (
    <div className="themeable min-h-screen bg-[#F8FAFC] lg:flex" data-testid="admin-panel">
      <PanelSidebar section={section} onSelect={go} badges={badges} collapsed={collapsed} onToggleCollapse={toggleCollapse} mobileOpen={mobileOpen} onCloseMobile={() => setMobileOpen(false)} />
      <div className="flex-1 min-w-0">
        <PanelTopbar onMenu={() => setMobileOpen(true)} crumb={[nav.group, nav.item.label].filter(Boolean).join(" / ")} />
        <main className="px-4 sm:px-6 lg:px-10 py-6 lg:py-8 max-w-[1500px] mx-auto">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-6 lg:mb-8">
            <div className="min-w-0">
              <h1 className="font-heading font-black text-2xl sm:text-3xl tracking-tight text-[#0F172A]" data-testid="panel-title">{nav.item.label}</h1>
              <p className="text-slate-500 text-sm mt-1" data-testid="panel-subtitle">{nav.item.hint}</p>
            </div>
            {isAudit && <NewAuditDialog />}
          </div>
          {section === "resumen" && <AdminOverview onGo={go} />}
          {isAudit && <AuditSubNav tab={section} onChange={go} />}
          {section === "clientes-auditoria" && <T.AdminAuditClients onOpenCase={(id) => { setOpenCaseId(id); go("consultoria"); }} />}
          {section === "auditorias" && <AuditList />}
          {section === "autorizaciones" && <T.AdminAuthorizations />}
          {section === "documentos" && <T.AdminDocGenerator />}
          {section === "ejemplos" && <AuditSamples />}
          {section === "consultoria" && <T.AdminConsulting openCaseId={openCaseId} />}
          {section === "clientes" && <T.AdminUsers />}
          {section === "pagos" && <T.AdminPayments />}
          {section === "cupones" && <T.AdminCoupons />}
          {section === "mensajes" && <T.AdminContacts />}
          {section === "reclamos" && <T.AdminComplaints />}
          {section === "correos" && <T.AdminMail onUnreadChange={badges.setMailUnread} />}
          {section === "blog" && <T.AdminBlog />}
          {section === "redes" && <T.AdminSocial />}
          {section === "rendimiento" && <T.AdminPerformance />}
          {section === "configuracion" && <T.AdminSettings onDirtyChange={(v) => { dirty.current = v; }} />}
        </main>
      </div>
      <ConfirmHost />
    </div>
  );
};
