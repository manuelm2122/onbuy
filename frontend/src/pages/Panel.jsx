import { useAuth } from "@/context/AuthContext";
import { PanelTopbar } from "@/components/panel/PanelTopbar";
import { AdminPanel } from "@/components/panel/AdminPanel";
import { AdminConsulting } from "@/components/adminTabs";

const ClientPanel = () => (
  <div className="themeable min-h-screen bg-[#F8FAFC]" data-testid="client-panel">
    <PanelTopbar />
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 py-8 lg:py-10">
      <div className="mb-8">
        <h1 className="font-heading font-black text-3xl tracking-tight text-[#0F172A]" data-testid="panel-title">Mi asesoría legal y contable</h1>
        <p className="text-slate-500 text-sm mt-1">Consulta con el agente y gestiona tus casos.</p>
      </div>
      <AdminConsulting />
    </main>
  </div>
);

export default function Panel() {
  const { user } = useAuth();
  return user?.role === "admin" ? <AdminPanel /> : <ClientPanel />;
}
