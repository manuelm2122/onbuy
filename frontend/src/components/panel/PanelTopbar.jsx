import { Link, useNavigate } from "react-router-dom";
import { LogOut, Menu } from "lucide-react";
import { ThemeToggle } from "@/components/ThemeToggle";
import { InstallAppButton } from "@/components/InstallAppButton";
import { useAuth } from "@/context/AuthContext";

export const PanelTopbar = ({ onMenu, crumb }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  return (
    <header className="sticky top-0 z-30 bg-[#020617] text-white border-b border-white/10">
      <div className="h-16 px-4 sm:px-6 lg:px-10 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          {onMenu ? (
            <button onClick={onMenu} className="lg:hidden p-2 -ml-2 text-slate-200 hover:text-white" aria-label="Abrir menú" data-testid="sidebar-open-btn"><Menu size={20} /></button>
          ) : (
            <Link to="/" onClick={() => window.scrollTo(0, 0)} className="font-heading font-black text-lg tracking-tight" data-testid="panel-logo">
              OnBuy<span className="text-[#0EA5E9]">Solutions</span>
            </Link>
          )}
          {crumb && <p className="text-sm text-slate-400 truncate" data-testid="panel-crumb">{crumb}</p>}
        </div>
        <div className="flex items-center gap-2.5 sm:gap-5 shrink-0">
          <InstallAppButton className="text-xs text-slate-300 hover:text-white border border-slate-700 hover:border-[#0EA5E9] px-3 py-1.5 rounded-full" />
          <ThemeToggle onDark />
          <span className="text-sm text-slate-300 hidden sm:block" data-testid="panel-user-name">{user?.name}</span>
          <button
            onClick={async () => { await logout(); navigate("/"); }}
            data-testid="panel-logout-btn"
            className="inline-flex items-center gap-2 text-sm text-slate-300 hover:text-white transition-colors"
          >
            <LogOut size={16} /> Salir
          </button>
        </div>
      </div>
    </header>
  );
};
