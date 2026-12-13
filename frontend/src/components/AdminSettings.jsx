import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { BackupPanel } from "@/components/BackupPanel";
import { PasswordForm } from "@/components/settings/PasswordForm";
import { SettingsSection } from "@/components/settings/SettingsSection";
import { SECTIONS, buildPayload, isDirty, sectionFields } from "@/components/settings/settingsSchema";

export const AdminSettings = ({ onDirtyChange }) => {
  const [params, setParams] = useSearchParams();
  const section = SECTIONS.find((x) => x.key === params.get("c")) || SECTIONS[0];
  const [s, setS] = useState(null);
  const [saved, setSaved] = useState(null);
  const [secrets, setSecrets] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get("/admin/settings").then(({ data }) => { setS(data); setSaved(data); }).catch(() => toast.error("No se pudo cargar la configuración"));
  }, []);

  const dirtyKeys = s ? SECTIONS.filter((x) => x.fields && isDirty(x, s, saved, secrets)).map((x) => x.key) : [];
  const anyDirty = dirtyKeys.length > 0;

  useEffect(() => {
    onDirtyChange?.(anyDirty);
    if (!anyDirty) return undefined;
    const warn = (e) => { e.preventDefault(); e.returnValue = ""; };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [anyDirty, onDirtyChange]);
  useEffect(() => () => onDirtyChange?.(false), [onDirtyChange]);

  const clearSecrets = () => setSecrets((prev) => Object.fromEntries(Object.entries(prev).filter(([k]) => !sectionFields(section).includes(k))));

  const save = async () => {
    setSaving(true);
    try {
      await api.put("/admin/settings", buildPayload(section, s, secrets));
      const { data } = await api.get("/admin/settings");
      const mine = sectionFields(section);
      setS((prev) => ({ ...data, ...Object.fromEntries(Object.entries(prev).filter(([k]) => !mine.includes(k) && SECTIONS.some((x) => sectionFields(x).includes(k)))) }));
      setSaved(data);
      clearSecrets();
      toast.success(`${section.label}: cambios guardados y aplicados.`);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setSaving(false);
    }
  };

  const discard = () => {
    setS((prev) => ({ ...prev, ...Object.fromEntries(sectionFields(section).map((k) => [k, saved[k]])) }));
    clearSecrets();
  };

  if (!s)
    return (
      <div className="bg-white border border-slate-200 p-12 flex justify-center">
        <div className="w-6 h-6 border-2 border-[#0284C7] border-t-transparent rounded-full animate-spin" />
      </div>
    );

  return (
    <div className="grid lg:grid-cols-[230px_minmax(0,1fr)] gap-5 lg:gap-8 items-start" data-testid="settings-layout">
      <nav className="flex lg:flex-col gap-1.5 overflow-x-auto lg:overflow-visible lg:sticky lg:top-24 -mx-4 px-4 lg:mx-0 lg:px-0 pb-1" data-testid="settings-nav">
        {SECTIONS.map((x) => {
          const active = x.key === section.key;
          return (
            <button key={x.key} type="button" onClick={() => setParams({ s: "configuracion", c: x.key })} data-testid={`settings-nav-${x.key}`} aria-current={active ? "page" : undefined}
              className={`shrink-0 flex items-center gap-2.5 px-3.5 py-2.5 rounded-lg text-sm font-medium whitespace-nowrap border transition-colors ${active ? "bg-[#0F172A] text-white border-[#0F172A]" : "bg-white text-slate-600 border-slate-200 hover:border-[#0284C7] hover:text-[#0284C7]"}`}>
              <x.icon size={16} strokeWidth={1.75} className="shrink-0" />
              {x.label}
              {dirtyKeys.includes(x.key) && <span className="ml-auto w-2 h-2 rounded-full bg-amber-500 shrink-0" title="Cambios sin guardar" data-testid={`settings-nav-dirty-${x.key}`} />}
            </button>
          );
        })}
      </nav>
      <div className="max-w-3xl min-w-0">
        {section.custom === "backup" ? <BackupPanel /> : (
          <SettingsSection section={section} s={s} secrets={secrets} dirty={dirtyKeys.includes(section.key)} saving={saving} onSave={save} onDiscard={discard}
            onChange={(f, v) => setS((prev) => ({ ...prev, [f]: v }))} onSecret={(f, v) => setSecrets((prev) => ({ ...prev, [f]: v }))}>
            {section.custom === "password" ? <PasswordForm /> : null}
          </SettingsSection>
        )}
      </div>
    </div>
  );
};
