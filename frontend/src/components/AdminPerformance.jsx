import { useState } from "react";
import { Clock, Loader2 } from "lucide-react";
import { usePerformance } from "@/hooks/usePerformance";
import { ResourceCards } from "@/components/performance/ResourceCards";
import { PerfDetails } from "@/components/performance/PerfDetails";
import { PerfHistory } from "@/components/performance/PerfHistory";
import { PerfStatus, PerfAlerts } from "@/components/performance/PerfAlerts";
import { fmtDuration } from "@/components/performance/perfFormat";

export const AdminPerformance = () => {
  const [range, setRange] = useState("1h");
  const { live, history, alerts, error } = usePerformance(range);

  if (!live)
    return error ? (
      <p className="text-sm text-red-600 py-10 text-center" data-testid="perf-error">No se pudo leer el estado del servidor. Se reintentará en unos segundos.</p>
    ) : (
      <div className="py-16 flex justify-center" data-testid="perf-loading"><Loader2 className="animate-spin text-[#0284C7]" size={22} /></div>
    );

  return (
    <div className="space-y-6" data-testid="admin-performance">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-heading font-bold text-[#0F172A] text-xl">Rendimiento del servidor</h2>
          <p className="text-xs text-slate-500 flex items-center gap-1.5 mt-0.5" data-testid="perf-uptime">
            <Clock size={12} /> Encendido hace {fmtDuration(live.uptime_seconds)}
          </p>
        </div>
        <p className="inline-flex items-center gap-2 text-xs text-slate-500 border border-slate-200 bg-white px-3 py-1.5 rounded-full" data-testid="perf-live-indicator">
          <span className="relative flex h-2 w-2">
            {!error && <span className="absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75 animate-ping" />}
            <span className={`relative inline-flex h-2 w-2 rounded-full ${error ? "bg-red-500" : "bg-emerald-500"}`} />
          </span>
          {error ? "Sin conexión" : "En vivo"} · {new Date(live.updated_at).toLocaleTimeString("es-PE")}
        </p>
      </div>
      <PerfStatus live={live} />
      <ResourceCards live={live} />
      <PerfDetails live={live} />
      <PerfHistory history={history} range={range} onRange={setRange} />
      <PerfAlerts alerts={alerts} />
    </div>
  );
};
