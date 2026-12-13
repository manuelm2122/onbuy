import { useEffect, useState } from "react";
import { Download, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api } from "@/lib/api";
import { downloadFromApi } from "@/lib/download";
import { inputCls } from "@/components/EvidencePicker";

const TemplateField = ({ field, value, fromCase, onChange }) => {
  const props = { value: value || "", onChange: (e) => onChange(field.name, e.target.value), maxLength: field.maxLength, placeholder: field.placeholder, "data-testid": `template-field-${field.name}`, className: inputCls };
  const wide = field.type === "textarea" || field.maxLength > 150;
  return (
    <label className={`block ${wide ? "sm:col-span-2" : ""}`}>
      <span className="flex items-center gap-2 text-xs font-semibold text-slate-600 mb-1">
        {field.label}
        {fromCase && <span data-testid={`template-from-case-${field.name}`} className="text-[10px] font-semibold text-[#0284C7] bg-sky-50 border border-sky-200 px-1.5 rounded-full">Del expediente</span>}
      </span>
      {field.type === "textarea" ? <textarea rows={field.name === "hechos" ? 5 : 2} {...props} />
        : field.type === "select" ? <select {...props}>{field.options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        : <input type={field.type === "date" ? "date" : "text"} inputMode={field.type === "number" ? "decimal" : undefined} {...props} />}
    </label>
  );
};

export const CaseTemplates = ({ caseId, open, onOpenChange }) => {
  const [data, setData] = useState(null);
  const [key, setKey] = useState("carta_notarial");
  const [values, setValues] = useState({});
  const [edited, setEdited] = useState(new Set());
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    setData(null);
    setEdited(new Set());
    api.get(`/cases/${caseId}/templates`).then((res) => { setData(res.data); setValues(res.data.values); }).catch(() => toast.error("No se pudieron cargar las plantillas"));
  }, [open, caseId]);

  const change = (name, value) => {
    setValues((v) => ({ ...v, [name]: value }));
    setEdited((s) => new Set(s).add(name));
  };

  const download = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await downloadFromApi(`/cases/${caseId}/templates/${key}/docx`, { method: "POST", body: { values }, fallback: "Documento.docx" });
      toast.success("Documento descargado en Word");
    } catch (err) {
      toast.error(err.message);
    } finally {
      setBusy(false);
    }
  };

  const template = data?.templates.find((t) => t.key === key);
  const groups = template ? [...new Set(template.fields.map((f) => f.group))] : [];

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-2xl max-h-[90dvh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">Plantillas rellenables</DialogTitle>
          <DialogDescription>Se llenan con los datos de tu expediente. Completa o corrige lo que falte y descarga el documento en Word. No usa IA ni gasta créditos.</DialogDescription>
        </DialogHeader>
        {!data ? (
          <div className="py-8 flex justify-center"><Loader2 className="animate-spin text-[#0284C7]" size={20} /></div>
        ) : (
          <form onSubmit={download} className="space-y-5 min-w-0">
            <div className="grid sm:grid-cols-3 gap-2" data-testid="template-picker">
              {data.templates.map((t) => (
                <button type="button" key={t.key} onClick={() => setKey(t.key)} data-testid={`template-option-${t.key}`} className={`text-left border px-3 py-2.5 transition-colors ${key === t.key ? "border-[#0284C7] bg-sky-50" : "border-slate-200 hover:border-slate-400"}`}>
                  <span className="block text-sm font-semibold text-[#0F172A]">{t.label}</span>
                  <span className="block text-[11px] text-slate-500 leading-snug">{t.hint}</span>
                </button>
              ))}
            </div>
            {groups.map((group) => (
              <fieldset key={group} className="min-w-0">
                <legend className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-2">{group}</legend>
                <div className="grid sm:grid-cols-2 gap-3">
                  {template.fields.filter((f) => f.group === group).map((f) => (
                    <TemplateField key={f.name} field={f} value={values[f.name]} onChange={change} fromCase={data.from_case.includes(f.name) && !edited.has(f.name)} />
                  ))}
                </div>
              </fieldset>
            ))}
            <p className="text-xs text-slate-500 leading-relaxed" data-testid="template-note">
              Lo que dejes vacío saldrá como una línea para llenar a mano. Tus datos quedan guardados en el caso para la próxima plantilla.
              {key !== "reclamo" && " Para que valga como carta notarial, llévala impresa y firmada a una notaría para su entrega."}
            </p>
            <button type="submit" disabled={busy} data-testid="template-download-btn" className="w-full sm:w-auto inline-flex items-center justify-center gap-2 bg-[#0F172A] hover:bg-slate-800 disabled:opacity-60 text-white font-semibold px-5 py-2.5 rounded-full text-sm transition-colors">
              {busy ? <Loader2 className="animate-spin" size={15} /> : <Download size={15} />} Descargar en Word
            </button>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
};
