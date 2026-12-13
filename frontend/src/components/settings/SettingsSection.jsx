import { Loader2, RotateCcw, Save } from "lucide-react";
import { SettingsField } from "@/components/settings/SettingsField";

export const SettingsSection = ({ section, s, secrets, dirty, saving, onChange, onSecret, onSave, onDiscard, children }) => (
  <section className="bg-white border border-slate-200 rounded-lg min-w-0" data-testid={`settings-section-${section.key}`}>
    <header className="flex items-start gap-3 p-5 sm:p-6 border-b border-slate-100">
      <span className="shrink-0 w-10 h-10 rounded-lg bg-sky-50 border border-sky-100 flex items-center justify-center"><section.icon className="text-[#0284C7]" size={19} strokeWidth={1.75} /></span>
      <div className="min-w-0">
        <h2 className="font-heading font-bold text-lg text-[#0F172A]" data-testid="settings-section-title">{section.label}</h2>
        <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">{section.description}</p>
      </div>
    </header>
    {children || (
      <form onSubmit={(e) => { e.preventDefault(); onSave(); }}>
        <div className="p-5 sm:p-6 grid sm:grid-cols-2 gap-x-5 gap-y-5">
          {section.fields.filter((x) => !x.show || x.show(s)).map((x, i) => (
            <SettingsField key={x.f || x.heading || `x-${i}`} field={x} s={s} secrets={secrets} onChange={onChange} onSecret={onSecret} />
          ))}
        </div>
        <footer className="sticky bottom-0 z-10 flex flex-wrap items-center justify-between gap-3 px-5 sm:px-6 py-3.5 bg-white border-t border-slate-200 rounded-b-lg">
          <p data-testid="settings-dirty-state" data-dirty={dirty} className={`text-xs font-semibold inline-flex items-center gap-2 ${dirty ? "text-amber-700" : "text-slate-400"}`}>
            <span className={`w-2 h-2 rounded-full ${dirty ? "bg-amber-500" : "bg-emerald-500"}`} />
            {dirty ? "Cambios sin guardar" : "Todo guardado"}
          </p>
          <div className="flex items-center gap-2">
            {dirty && (
              <button type="button" onClick={onDiscard} data-testid="settings-discard-btn" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-[#0F172A] px-3 py-2 transition-colors">
                <RotateCcw size={13} /> Descartar
              </button>
            )}
            <button type="submit" disabled={!dirty || saving} data-testid="settings-save-btn" className="inline-flex items-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold px-5 py-2.5 rounded-full text-sm transition-colors">
              {saving ? <Loader2 className="animate-spin" size={15} /> : <Save size={15} />} {saving ? "Guardando…" : `Guardar ${section.label.toLowerCase()}`}
            </button>
          </div>
        </footer>
      </form>
    )}
  </section>
);
