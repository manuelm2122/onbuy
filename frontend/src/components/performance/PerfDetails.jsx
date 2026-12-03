import { Boxes, Database, Activity } from "lucide-react";
import { cardCls, labelCls, fmtBytes, fmtMs } from "@/components/performance/perfFormat";

const Unavailable = () => <span className="text-slate-400 italic">No disponible</span>;

const Components = ({ components }) => (
  <div className={cardCls} data-testid="perf-components">
    <p className={`${labelCls} flex items-center gap-2`}><Boxes size={14} className="text-[#0284C7]" /> Consumo por componente</p>
    <div className="mt-4 overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-[10px] tracking-[0.12em] uppercase text-slate-500">
            <th className="pb-2 font-semibold">Componente</th>
            <th className="pb-2 font-semibold text-right">CPU</th>
            <th className="pb-2 font-semibold text-right">Memoria</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {components.map((c) => (
            <tr key={c.key} data-testid={`perf-component-${c.key}`}>
              <td className="py-2.5 text-[#0F172A] font-medium">{c.label}</td>
              {c.available ? (
                <>
                  <td className="py-2.5 text-right tabular-nums text-[#0F172A]">{c.cpu_percent.toFixed(1)} %</td>
                  <td className="py-2.5 text-right tabular-nums text-[#0F172A] whitespace-nowrap">{fmtBytes(c.memory_bytes)} <span className="text-slate-400">({c.memory_percent} %)</span></td>
                </>
              ) : (
                <td colSpan={2} className="py-2.5 text-right text-xs"><Unavailable /></td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
    <p className="text-[11px] text-slate-400 mt-3 leading-relaxed">Porcentajes sobre el total del servidor. Un componente aparece como «no disponible» si no se ejecuta en este servidor o no se puede identificar.</p>
  </div>
);

const Storage = ({ storage }) => (
  <div className={cardCls} data-testid="perf-storage">
    <p className={`${labelCls} flex items-center gap-2`}><Database size={14} className="text-[#0284C7]" /> Espacio que ocupan los datos</p>
    <ul className="mt-4 space-y-4">
      {storage.map((s) => (
        <li key={s.key} data-testid={`perf-storage-${s.key}`}>
          <div className="flex justify-between gap-3 text-sm">
            <span className="text-[#0F172A] font-medium min-w-0">{s.label}</span>
            <span className="tabular-nums text-[#0F172A] shrink-0">{s.available ? fmtBytes(s.bytes) : <Unavailable />}</span>
          </div>
          {s.available && s.disk_percent != null && (
            <>
              <div className="mt-1.5 h-1.5 bg-slate-200 rounded-full overflow-hidden">
                <div className="h-full bg-[#0284C7] rounded-full" style={{ width: `${Math.max(1, Math.min(100, s.disk_percent))}%` }} />
              </div>
              <p className="text-[11px] text-slate-400 mt-1">{s.disk_percent < 0.01 ? "menos del 0,01" : s.disk_percent} % del disco</p>
            </>
          )}
        </li>
      ))}
    </ul>
  </div>
);

const AppActivity = ({ activity }) => {
  const items = [
    ["rpm", "Solicitudes por minuto", activity.rpm],
    ["avg", "Respuesta promedio", fmtMs(activity.avg_ms)],
    ["p95", "Más lentas (95 %)", fmtMs(activity.p95_ms)],
    ["max", "La más lenta", fmtMs(activity.max_ms)],
    ["errors", "Errores", `${activity.errors} (${activity.error_rate} %)`],
  ];
  return (
    <div className={cardCls} data-testid="perf-activity">
      <p className={`${labelCls} flex items-center gap-2`}><Activity size={14} className="text-[#0284C7]" /> Actividad de la aplicación</p>
      <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-4">
        {items.map(([key, label, value]) => (
          <div key={key} className="min-w-0" data-testid={`perf-activity-${key}`}>
            <dt className="text-[11px] text-slate-500">{label}</dt>
            <dd className={`font-heading font-bold text-xl tabular-nums ${key === "errors" && activity.errors > 0 ? "text-red-600" : "text-[#0F172A]"}`}>{value}</dd>
          </div>
        ))}
      </dl>
      <p className="text-[11px] text-slate-400 mt-3 leading-relaxed">Último minuto. Solo cuenta las solicitudes que atiende la aplicación, no las que resuelve el servidor web.</p>
    </div>
  );
};

export const PerfDetails = ({ live }) => (
  <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
    <Components components={live.components} />
    <Storage storage={live.storage} />
    <AppActivity activity={live.activity} />
  </div>
);
