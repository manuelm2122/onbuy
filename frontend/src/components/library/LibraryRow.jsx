import { useState } from "react";
import { Check, Download, Eye, FileText, FileUp, Loader2, Pencil, RotateCcw, Trash2, X } from "lucide-react";
import { fmtDate } from "@/components/consulting/caseMeta";

const ghost = "inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-50 text-slate-600 font-semibold px-3 py-2 rounded-full text-[11px] transition-colors";
const iconBtn = "p-2 text-slate-400 hover:text-[#0284C7] disabled:opacity-40 transition-colors";
const size = (b) => (b >= 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);
export const canPreview = (item) => item.type === "doc" || item.mime_type === "application/pdf" || (item.mime_type || "").startsWith("image/");
const splitExt = (item) => {
  const dot = item.type === "file" ? item.name.lastIndexOf(".") : -1;
  return dot > 0 ? [item.name.slice(0, dot), item.name.slice(dot)] : [item.name, ""];
};

const NameEditor = ({ item, onSave, onCancel }) => {
  const [stem, ext] = splitExt(item);
  const [value, setValue] = useState(stem);
  const [saving, setSaving] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    if (await onSave(item, value)) onCancel();
    else setSaving(false);
  };
  return (
    <form onSubmit={submit} className="flex items-center gap-1">
      <input autoFocus value={value} maxLength={140} onChange={(e) => setValue(e.target.value)} data-testid={`library-rename-input-${item.key}`}
        className="flex-1 min-w-0 border border-slate-300 focus:border-[#0284C7] outline-none px-2.5 py-2 text-sm bg-white rounded-md transition-colors" />
      {ext && <span className="text-xs text-slate-400 shrink-0">{ext}</span>}
      <button type="submit" disabled={saving || value.trim().length < 4} aria-label="Guardar nombre" data-testid={`library-rename-save-${item.key}`} className="shrink-0 p-2 text-emerald-600 disabled:opacity-40">
        {saving ? <Loader2 size={15} className="animate-spin" /> : <Check size={15} />}
      </button>
      <button type="button" onClick={onCancel} aria-label="Cancelar" data-testid={`library-rename-cancel-${item.key}`} className="shrink-0 p-2 text-slate-400 hover:text-red-600 transition-colors">
        <X size={15} />
      </button>
    </form>
  );
};

const Actions = ({ item, lib, onEdit }) => {
  const loading = lib.busy === `dl-${item.key}`;
  if (lib.trash)
    return (
      <>
        <button onClick={() => lib.restore([item.key])} data-testid={`library-restore-${item.key}`} className={ghost}><RotateCcw size={12} /> Restaurar</button>
        <button onClick={() => lib.purge([item.key])} data-testid={`library-purge-${item.key}`} className={`${ghost} hover:border-red-400 hover:text-red-600`}><Trash2 size={12} /> Borrar</button>
      </>
    );
  return (
    <>
      {item.type === "doc" ? (
        <>
          <button onClick={() => lib.download(item)} disabled={loading} data-testid={`library-download-${item.key}`}
            className="inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white font-semibold px-3 py-2 rounded-full text-[11px] transition-colors">
            {loading ? <Loader2 size={12} className="animate-spin" /> : <Download size={12} />} PDF
          </button>
          <button onClick={() => lib.download(item, "docx")} disabled={loading} data-testid={`library-download-word-${item.key}`} className={ghost}><Download size={12} /> Word</button>
        </>
      ) : (
        <button onClick={() => lib.download(item)} disabled={loading} data-testid={`library-download-${item.key}`}
          className="inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white font-semibold px-3 py-2 rounded-full text-[11px] transition-colors">
          {loading ? <Loader2 size={12} className="animate-spin" /> : <Download size={12} />} Descargar
        </button>
      )}
      {canPreview(item) && <button onClick={() => lib.setPreview(item)} title="Vista previa" aria-label="Vista previa" data-testid={`library-preview-${item.key}`} className={iconBtn}><Eye size={15} /></button>}
      <button onClick={onEdit} title="Cambiar nombre" aria-label="Cambiar nombre" data-testid={`library-rename-${item.key}`} className={iconBtn}><Pencil size={14} /></button>
      <button onClick={() => lib.remove([item.key])} title="Enviar a la papelera" aria-label="Enviar a la papelera" data-testid={`library-delete-${item.key}`} className={`${iconBtn} hover:text-red-600`}><Trash2 size={14} /></button>
    </>
  );
};

export const LibraryRow = ({ item, lib }) => {
  const [editing, setEditing] = useState(false);
  const checked = lib.selected.has(item.key);
  const Icon = item.type === "doc" ? FileText : FileUp;
  return (
    <li data-testid={`library-doc-${item.key}`}
      className={`flex gap-3 rounded-lg border p-3 sm:p-3.5 transition-colors ${checked ? "border-[#0284C7] bg-sky-50" : "border-slate-200 bg-white hover:border-slate-300"}`}>
      <input type="checkbox" checked={checked} onChange={() => lib.toggle(item.key)} aria-label={`Seleccionar ${item.name}`} data-testid={`library-check-${item.key}`}
        className="mt-1 w-[18px] h-[18px] shrink-0 accent-[#0284C7] cursor-pointer" />
      <div className="min-w-0 flex-1">
        {editing ? <NameEditor item={item} onSave={lib.rename} onCancel={() => setEditing(false)} /> : (
          <p className="flex items-start gap-2 text-sm font-semibold text-[#0F172A] leading-snug break-words" data-testid={`library-name-${item.key}`}>
            <Icon size={16} strokeWidth={1.6} className={`shrink-0 mt-0.5 ${item.type === "doc" ? "text-[#0284C7]" : "text-emerald-600"}`} />
            {canPreview(item) && !lib.trash
              ? <button type="button" onClick={() => lib.setPreview(item)} data-testid={`library-open-${item.key}`} className="min-w-0 text-left hover:text-[#0284C7] transition-colors">{item.name}</button>
              : <span className="min-w-0">{item.name}</span>}
          </p>
        )}
        <p className="mt-1 text-[11px] text-slate-400">
          {item.type === "doc" ? "Redactado por el agente" : "Subido al expediente"}
          {item.created_at ? ` · ${fmtDate(item.created_at)}` : ""}
          {item.type === "file" && item.size ? ` · ${size(item.size)}` : ""}
        </p>
        {lib.trash && (
          <p className="mt-1 text-[11px] font-semibold text-amber-700" data-testid={`library-days-left-${item.key}`}>
            {item.days_left > 0 ? `Se borra en ${item.days_left} día${item.days_left === 1 ? "" : "s"}` : "Se borra hoy"}
          </p>
        )}
        {item.detail && <p className="mt-1 text-xs text-slate-500 leading-relaxed line-clamp-2">{item.detail}</p>}
        <div className="mt-2.5 flex flex-wrap items-center gap-1.5"><Actions item={item} lib={lib} onEdit={() => setEditing(true)} /></div>
      </div>
    </li>
  );
};
