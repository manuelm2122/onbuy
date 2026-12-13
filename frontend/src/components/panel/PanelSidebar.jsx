import { Link } from "react-router-dom";
import { PanelLeftClose, PanelLeftOpen, X } from "lucide-react";
import { NAV_GROUPS, isActive } from "@/components/panel/panelNav";

const BADGE_CLS = { mail: "bg-[#0284C7]", invoices: "bg-amber-500", critical: "bg-red-600", warning: "bg-amber-500" };

const NavBadge = ({ item, badges, collapsed }) => {
  const perf = item.badge === "perf" && badges.perfLevel !== "normal";
  const count = item.badge === "mail" ? badges.mailUnread : item.badge === "invoices" ? badges.pendingInvoices : 0;
  if (!perf && !count) return null;
  const cls = perf ? BADGE_CLS[badges.perfLevel === "critical" ? "critical" : "warning"] : BADGE_CLS[item.badge];
  const testId = { mail: "tab-correos-unread", invoices: "tab-clientes-invoices-badge", perf: "tab-rendimiento-alert" }[item.badge];
  if (collapsed) return <span data-testid={testId} className={`absolute top-1.5 right-1.5 w-2 h-2 rounded-full ${cls}`} />;
  return (
    <span data-testid={testId} className={`ml-auto text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full ${cls}`}>
      {perf ? (badges.perfLevel === "critical" ? "Crítico" : "Atención") : count}
    </span>
  );
};

export const PanelSidebar = ({ section, onSelect, badges, collapsed, onToggleCollapse, mobileOpen, onCloseMobile }) => (
  <>
    {mobileOpen && <div className="fixed inset-0 z-40 bg-black/60 lg:hidden" onClick={onCloseMobile} data-testid="sidebar-backdrop" />}
    <aside
      data-testid="panel-sidebar"
      className={`fixed lg:sticky top-0 left-0 z-50 h-dvh shrink-0 bg-[#020617] text-white border-r border-white/10 flex flex-col w-72 transition-[transform,width] duration-200 ${mobileOpen ? "translate-x-0" : "-translate-x-full"} lg:translate-x-0 ${collapsed ? "lg:w-[68px]" : "lg:w-64"}`}
    >
      <div className="h-16 shrink-0 flex items-center justify-between px-5 border-b border-white/10">
        <Link to="/" onClick={() => window.scrollTo(0, 0)} className="font-heading font-black text-lg tracking-tight" data-testid="panel-logo">
          <span className={collapsed ? "lg:hidden" : ""}>OnBuy<span className="text-[#0EA5E9]">Solutions</span></span>
          {collapsed && <span className="hidden lg:inline">O<span className="text-[#0EA5E9]">B</span></span>}
        </Link>
        <button onClick={onCloseMobile} className="lg:hidden text-slate-300 hover:text-white p-1" aria-label="Cerrar menú" data-testid="sidebar-close-btn"><X size={18} /></button>
      </div>
      <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-5" data-testid="panel-nav">
        {NAV_GROUPS.map((group) => (
          <div key={group.label || "inicio"}>
            {group.label && <p className={`px-3 mb-1.5 text-[10px] font-bold uppercase tracking-[0.16em] text-slate-500 ${collapsed ? "lg:hidden" : ""}`}>{group.label}</p>}
            <div className="space-y-0.5">
              {group.items.map((item) => {
                const active = isActive(item, section);
                return (
                  <button
                    key={item.key}
                    type="button"
                    onClick={() => onSelect(item.key)}
                    data-testid={item.testId}
                    data-state={active ? "active" : "inactive"}
                    aria-current={active ? "page" : undefined}
                    title={collapsed ? item.label : undefined}
                    className={`relative w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${active ? "bg-[#0284C7] text-white" : "text-slate-300 hover:bg-white/10 hover:text-white"} ${collapsed ? "lg:justify-center lg:px-0" : ""}`}
                  >
                    <item.icon size={18} strokeWidth={1.75} className="shrink-0" />
                    <span className={`truncate ${collapsed ? "lg:hidden" : ""}`}>{item.label}</span>
                    <span className={collapsed ? "lg:hidden ml-auto" : "ml-auto"}><NavBadge item={item} badges={badges} /></span>
                    {collapsed && <span className="hidden lg:block"><NavBadge item={item} badges={badges} collapsed /></span>}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </nav>
      <button
        onClick={onToggleCollapse}
        data-testid="sidebar-collapse-btn"
        className="hidden lg:flex items-center gap-3 h-12 shrink-0 px-6 border-t border-white/10 text-xs text-slate-400 hover:text-white transition-colors"
      >
        {collapsed ? <PanelLeftOpen size={17} /> : <><PanelLeftClose size={17} /> Plegar menú</>}
      </button>
    </aside>
  </>
);
