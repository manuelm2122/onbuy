import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { cardCls, labelCls, fmtRate, fmtMs } from "@/components/performance/perfFormat";

export const RANGE_OPTIONS = [["1h", "Última hora"], ["24h", "24 horas"], ["7d", "7 días"]];

const pct = (v) => `${v} %`;
const CHARTS = [
  { id: "cpu", title: "CPU", lines: [["cpu", "CPU", "#0284C7"]], fmt: pct, percent: true, stat: "cpu" },
  { id: "memory", title: "Memoria", lines: [["memory", "Memoria", "#0284C7"], ["swap", "Intercambio", "#F59E0B"]], fmt: pct, percent: true, stat: "memory" },
  { id: "disk", title: "Disco", lines: [["disk", "Disco", "#0284C7"]], fmt: pct, percent: true, stat: "disk" },
  { id: "network", title: "Red", lines: [["net_in", "Recibido", "#10B981"], ["net_out", "Enviado", "#0284C7"]], fmt: fmtRate, stat: "net_in", statLabel: "recibido" },
  { id: "requests", title: "Solicitudes por minuto", lines: [["rpm", "Solicitudes/min", "#0284C7"]], fmt: (v) => `${v}`, stat: "rpm" },
  { id: "response", title: "Tiempo de respuesta", lines: [["avg_ms", "Promedio", "#0284C7"], ["p95_ms", "Más lentas", "#F59E0B"]], fmt: fmtMs, stat: "avg_ms", statLabel: "promedio" },
];

const tickTime = (range) => (t) =>
  new Date(t).toLocaleString("es-PE", range === "7d" ? { day: "2-digit", month: "short" } : { hour: "2-digit", minute: "2-digit" });

const fullTime = (t) => new Date(t).toLocaleString("es-PE", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });

const Chart = ({ chart, history, range }) => {
  const stat = history.stats[chart.stat];
  return (
    <div className={cardCls} data-testid={`perf-chart-${chart.id}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <p className={labelCls}>{chart.title}</p>
        <p className="text-[11px] text-slate-500 tabular-nums" data-testid={`perf-chart-${chart.id}-stats`}>
          {stat ? `Máx. ${chart.fmt(stat.max)} · Prom. ${chart.fmt(stat.avg)}${chart.statLabel ? ` (${chart.statLabel})` : ""}` : "Sin datos en el periodo"}
        </p>
      </div>
      <div className="h-44 mt-3 -ml-2">
        <ResponsiveContainer width="100%" height="100%" minWidth={0} initialDimension={{ width: 320, height: 176 }}>
          <LineChart data={history.points} margin={{ top: 4, right: 6, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="#94A3B8" strokeOpacity={0.18} vertical={false} />
            <XAxis dataKey="t" type="number" scale="time" domain={["dataMin", "dataMax"]} tickFormatter={tickTime(range)} tick={{ fontSize: 10, fill: "#94A3B8" }} tickLine={false} axisLine={false} minTickGap={36} />
            <YAxis domain={chart.percent ? [0, 100] : [0, "auto"]} tickFormatter={(v) => chart.fmt(v).replace(" ", "\u00A0")} tick={{ fontSize: 10, fill: "#94A3B8" }} tickLine={false} axisLine={false} width={chart.percent ? 48 : 68} />
            {chart.percent && <ReferenceLine y={80} stroke="#F59E0B" strokeDasharray="4 4" strokeOpacity={0.7} />}
            {chart.percent && <ReferenceLine y={90} stroke="#DC2626" strokeDasharray="4 4" strokeOpacity={0.7} />}
            <Tooltip
              labelFormatter={fullTime}
              formatter={(value, name) => [chart.fmt(value), name]}
              contentStyle={{ background: "#0F172A", border: "1px solid #1E293B", borderRadius: 6, fontSize: 12 }}
              labelStyle={{ color: "#94A3B8" }}
              itemStyle={{ color: "#F8FAFC" }}
            />
            {chart.lines.map(([key, name, color]) => (
              <Line key={key} dataKey={key} name={name} stroke={color} strokeWidth={1.8} dot={false} isAnimationActive={false} connectNulls={false} />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
      {chart.lines.length > 1 && (
        <div className="flex flex-wrap gap-x-4 gap-y-1 mt-2">
          {chart.lines.map(([key, name, color]) => (
            <span key={key} className="inline-flex items-center gap-1.5 text-[11px] text-slate-500">
              <span className="w-2.5 h-0.5 rounded-full" style={{ background: color }} /> {name}
            </span>
          ))}
        </div>
      )}
    </div>
  );
};

export const PerfHistory = ({ history, range, onRange }) => (
  <section data-testid="perf-history">
    <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
      <div>
        <h3 className="font-heading font-bold text-[#0F172A] text-lg">Historial</h3>
        <p className="text-xs text-slate-500">Una medición por minuto. Se conservan los últimos 7 días; los tramos vacíos son momentos sin registro.</p>
      </div>
      <div className="inline-flex border border-slate-200 bg-white p-1 rounded-full" role="group" data-testid="perf-range-selector">
        {RANGE_OPTIONS.map(([value, label]) => (
          <button
            key={value}
            onClick={() => onRange(value)}
            data-testid={`perf-range-${value}`}
            aria-pressed={range === value}
            className={`px-3 sm:px-4 py-1.5 rounded-full text-xs font-semibold transition-colors ${range === value ? "bg-[#0284C7] text-white" : "text-slate-500 hover:text-[#0284C7]"}`}
          >
            {label}
          </button>
        ))}
      </div>
    </div>
    {!history ? (
      <p className="text-sm text-slate-400 py-10 text-center" data-testid="perf-history-loading">Cargando historial…</p>
    ) : (
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {CHARTS.map((chart) => <Chart key={chart.id} chart={chart} history={history} range={range} />)}
      </div>
    )}
  </section>
);
