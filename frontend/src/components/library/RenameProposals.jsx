import { useState } from "react";
import { ArrowDown, Loader2, Sparkles } from "lucide-react";

const splitExt = (r) => {
  const dot = r.type === "file" ? r.new.lastIndexOf(".") : -1;
  return dot > 0 ? [r.new.slice(0, dot), r.new.slice(dot)] : [r.new, ""];
};

export const RenameProposals = ({ lib }) => {
  const [rows, setRows] = useState(() => lib.proposals.map((p) => ({ ...p, on: true, stem: splitExt(p)[0], ext: splitExt(p)[1] })));
  const update = (key, patch) => setRows((prev) => prev.map((r) => (r.key === key ? { ...r, ...patch } : r)));
  const active = rows.filter((r) => r.on && r.stem.trim().length >= 4);

  return (
    <div className="space-y-3" data-testid="library-proposals">
      <p className="flex items-start gap-2 text-xs text-slate-600 bg-sky-50 border border-sky-200 rounded-lg px-3 py-2.5 leading-relaxed">
        <Sparkles size={14} className="text-[#0284C7] shrink-0 mt-0.5" />
        La IA propone estos nombres. Puedes editarlos o desmarcar los que no quieras cambiar. No consume créditos.
      </p>
      <ul className="space-y-2">
        {rows.map((r) => (
          <li key={r.key} className={`flex gap-3 rounded-lg border p-3 transition-colors ${r.on ? "border-slate-200 bg-white" : "border-slate-200 bg-slate-50 opacity-60"}`} data-testid={`library-proposal-${r.key}`}>
            <input type="checkbox" checked={r.on} onChange={(e) => update(r.key, { on: e.target.checked })} data-testid={`library-proposal-check-${r.key}`} className="mt-1 w-[18px] h-[18px] shrink-0 accent-[#0284C7]" />
            <div className="min-w-0 flex-1">
              <p className="text-xs text-slate-400 line-through break-words">{r.old}</p>
              <ArrowDown size={12} className="text-slate-300 my-1" />
              <div className="flex items-center gap-1">
                <input value={r.stem} maxLength={140} disabled={!r.on} onChange={(e) => update(r.key, { stem: e.target.value })} data-testid={`library-proposal-input-${r.key}`}
                  className="flex-1 min-w-0 border border-slate-300 focus:border-[#0284C7] outline-none px-2.5 py-2 text-sm font-semibold text-[#0F172A] bg-white rounded-md transition-colors" />
                {r.ext && <span className="text-xs text-slate-400 shrink-0">{r.ext}</span>}
              </div>
            </div>
          </li>
        ))}
      </ul>
      <div className="flex flex-col-reverse sm:flex-row gap-2 sm:justify-end sticky bottom-0 bg-white pt-2">
        <button onClick={() => lib.setProposals(null)} data-testid="library-proposals-cancel" className="border border-slate-300 hover:border-slate-400 text-slate-600 font-semibold px-4 py-2.5 rounded-full text-xs transition-colors">Cancelar</button>
        <button onClick={() => lib.applyNames(active.map((r) => ({ key: r.key, new: r.stem.trim() })))} disabled={!active.length || lib.busy === "apply"} data-testid="library-proposals-apply"
          className="inline-flex items-center justify-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white font-semibold px-4 py-2.5 rounded-full text-xs transition-colors">
          {lib.busy === "apply" && <Loader2 size={13} className="animate-spin" />} Aplicar {active.length} nombre{active.length === 1 ? "" : "s"}
        </button>
      </div>
    </div>
  );
};
