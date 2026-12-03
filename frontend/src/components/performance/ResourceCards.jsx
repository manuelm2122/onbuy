import { Cpu, MemoryStick, HardDrive, Network, ArrowDown, ArrowUp } from "lucide-react";
import { TONES, cardCls, labelCls, fmtBytes, fmtRate, levelOf } from "@/components/performance/perfFormat";

const UsageCard = ({ id, icon: Icon, title, percent, thresholds, lines }) => {
  const level = levelOf(percent, thresholds);
  const tone = TONES[level];
  return (
    <div className={cardCls} data-testid={`perf-card-${id}`}>
      <div className="flex items-center justify-between gap-2">
        <p className={`${labelCls} flex items-center gap-2`}><Icon size={14} className="text-[#0284C7]" /> {title}</p>
        <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${tone.badge}`} data-testid={`perf-card-${id}-level`}>{tone.label}</span>
      </div>
      <p className={`font-heading font-black text-4xl mt-3 tabular-nums ${level === "normal" ? "text-[#0F172A]" : tone.text}`} data-testid={`perf-card-${id}-percent`}>
        {percent.toFixed(1)}<span className="text-xl font-bold"> %</span>
      </p>
      <div className="mt-3 h-2 bg-slate-200 rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-[width] duration-700 ${tone.bar}`} style={{ width: `${Math.min(100, percent)}%` }} />
      </div>
      <dl className="mt-4 space-y-1">
        {lines.map(([k, v]) => (
          <div key={k} className="flex justify-between gap-3 text-xs">
            <dt className="text-slate-500">{k}</dt>
            <dd className="text-[#0F172A] font-medium tabular-nums text-right">{v}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
};

const NetworkCard = ({ network }) => (
  <div className={cardCls} data-testid="perf-card-network">
    <p className={`${labelCls} flex items-center gap-2`}><Network size={14} className="text-[#0284C7]" /> Tráfico de red</p>
    <div className="mt-3 space-y-2">
      <p className="flex items-center gap-2 font-heading font-black text-2xl text-[#0F172A] tabular-nums" data-testid="perf-net-in">
        <ArrowDown size={18} className="text-emerald-500 shrink-0" /> {fmtRate(network.in_bps)}
      </p>
      <p className="flex items-center gap-2 font-heading font-black text-2xl text-[#0F172A] tabular-nums" data-testid="perf-net-out">
        <ArrowUp size={18} className="text-[#0284C7] shrink-0" /> {fmtRate(network.out_bps)}
      </p>
    </div>
    <dl className="mt-4 space-y-1">
      {[["Recibido (acumulado)", fmtBytes(network.total_in)], ["Enviado (acumulado)", fmtBytes(network.total_out)]].map(([k, v]) => (
        <div key={k} className="flex justify-between gap-3 text-xs">
          <dt className="text-slate-500">{k}</dt>
          <dd className="text-[#0F172A] font-medium tabular-nums">{v}</dd>
        </div>
      ))}
    </dl>
  </div>
);

export const ResourceCards = ({ live }) => {
  const { cpu, memory, disk, network, thresholds } = live;
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4" data-testid="perf-resource-cards">
      <UsageCard id="cpu" icon={Cpu} title="CPU" percent={cpu.percent} thresholds={thresholds} lines={[
        ["Núcleos", cpu.cores],
        ["Carga 1 / 5 / 15 min", cpu.load.join(" / ")],
      ]} />
      <UsageCard id="memory" icon={MemoryStick} title="Memoria" percent={memory.percent} thresholds={thresholds} lines={[
        ["Usada", `${fmtBytes(memory.used)} de ${fmtBytes(memory.total)}`],
        ["Libre", fmtBytes(memory.available)],
        ["Intercambio", memory.swap_total ? `${fmtBytes(memory.swap_used)} de ${fmtBytes(memory.swap_total)}` : "Sin intercambio"],
      ]} />
      <UsageCard id="disk" icon={HardDrive} title="Disco" percent={disk.percent} thresholds={thresholds} lines={[
        ["Usado", `${fmtBytes(disk.used)} de ${fmtBytes(disk.total)}`],
        ["Libre", fmtBytes(disk.free)],
      ]} />
      <NetworkCard network={network} />
    </div>
  );
};
