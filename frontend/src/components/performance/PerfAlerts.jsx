import { AlertTriangle, CheckCircle2, MailWarning } from "lucide-react";
import { TONES, cardCls, labelCls, fmtDuration, fmtDateTime } from "@/components/performance/perfFormat";

export const PerfStatus = ({ live }) => {
  const { status, thresholds, email_configured: emailOk } = live;
  const tone = TONES[status.level];
  const Icon = status.level === "normal" ? CheckCircle2 : AlertTriangle;
  return (
    <div className={`border p-4 sm:p-5 ${tone.badge}`} data-testid="perf-status-banner">
      <div className="flex items-start gap-3">
        <Icon size={22} className="shrink-0 mt-0.5" />
        <div className="min-w-0">
          <p className="font-heading font-bold text-lg" data-testid="perf-status-level">Estado general: {tone.label}</p>
          {status.active.length === 0 ? (
            <p className="text-sm mt-0.5">Ningún recurso está cerca de su límite.</p>
          ) : (
            <ul className="text-sm mt-1 space-y-0.5" data-testid="perf-status-causes">
              {status.active.map((a) => (
                <li key={a.id}>
                  <b>{a.resource_label}</b> al {a.value.toFixed(1)} % ({TONES[a.level].label}, límite {a.limit} %) desde hace {fmtDuration(a.duration_seconds)}.
                </li>
              ))}
            </ul>
          )}
          <p className="text-xs mt-2 opacity-80">
            Atención desde {thresholds.warning} % y Crítico desde {thresholds.critical} %. CPU y memoria avisan si se mantienen {thresholds.sustain_minutes} minutos seguidos; el disco, de inmediato.
          </p>
        </div>
      </div>
      {!emailOk && (
        <p className="mt-3 flex items-start gap-2 text-xs border-t border-current/20 pt-3" data-testid="perf-email-warning">
          <MailWarning size={14} className="shrink-0 mt-0.5" />
          La cuenta de correo no está configurada: los avisos se muestran solo aquí y no se envían por correo. Configúrala en la pestaña «Configuración».
        </p>
      )}
    </div>
  );
};

export const PerfAlerts = ({ alerts }) => (
  <section className={cardCls} data-testid="perf-alerts">
    <p className={labelCls}>Avisos de los últimos 7 días</p>
    {!alerts ? (
      <p className="text-sm text-slate-400 py-6 text-center">Cargando avisos…</p>
    ) : alerts.length === 0 ? (
      <p className="text-sm text-slate-500 py-6 text-center" data-testid="perf-alerts-empty">No hubo avisos en los últimos 7 días.</p>
    ) : (
      <div className="mt-3 overflow-x-auto">
        <table className="w-full text-sm min-w-[520px]">
          <thead>
            <tr className="text-left text-[10px] tracking-[0.12em] uppercase text-slate-500">
              <th className="pb-2 font-semibold">Fecha</th>
              <th className="pb-2 font-semibold">Recurso</th>
              <th className="pb-2 font-semibold">Nivel</th>
              <th className="pb-2 font-semibold text-right">Máximo</th>
              <th className="pb-2 font-semibold text-right">Duración</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {alerts.map((a) => (
              <tr key={a.id} data-testid={`perf-alert-${a.id}`}>
                <td className="py-2.5 text-slate-600 whitespace-nowrap">{fmtDateTime(a.started_at)}</td>
                <td className="py-2.5 text-[#0F172A] font-medium">{a.resource_label}</td>
                <td className="py-2.5">
                  <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${TONES[a.max_level].badge}`}>{TONES[a.max_level].label}</span>
                </td>
                <td className="py-2.5 text-right tabular-nums text-[#0F172A]">{a.peak.toFixed(1)} %</td>
                <td className="py-2.5 text-right text-slate-600 whitespace-nowrap">{fmtDuration(a.duration_seconds)}{a.active && " · en curso"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    )}
  </section>
);
