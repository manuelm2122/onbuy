import { useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, AudioLines, Check, CheckCircle2, FileText, Loader2, Pencil, UploadCloud, X } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api, formatApiErrorDetail } from "@/lib/api";
import { uploadCaseFile, MAX_UPLOAD } from "@/lib/caseUpload";

const ACCEPT = ".pdf,.png,.jpg,.jpeg,.webp,.csv,.txt,.xlsx,.xls,.mp4,.mov,.webm,.avi,.mp3,.wav,.m4a,.ogg";
const STATUS = {
  listo: { label: "Leído", cls: "text-emerald-600", Icon: CheckCircle2 },
  pendiente: { label: "Leyendo…", cls: "text-amber-600", Icon: Loader2 },
  grande: { label: "Archivo pesado", cls: "text-slate-500", Icon: FileText },
  error: { label: "No se pudo leer", cls: "text-red-600", Icon: AlertCircle },
};

const FileName = ({ caseId, file, onRenamed }) => {
  const [value, setValue] = useState(null);
  const [busy, setBusy] = useState(false);
  const ext = file.filename.includes(".") ? file.filename.slice(file.filename.lastIndexOf(".")) : "";

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.put(`/cases/${caseId}/files/${file.stored_name}/name`, { name: value });
      toast.success("Nombre actualizado");
      setValue(null);
      await onRenamed();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setBusy(false);
    }
  };

  if (value === null)
    return (
      <div className="flex items-center gap-1.5 min-w-0">
        <p className="text-xs font-semibold text-[#0F172A] truncate" data-testid={`case-upload-name-${file.stored_name}`}>{file.filename}</p>
        <button type="button" onClick={() => setValue(file.filename.slice(0, file.filename.length - ext.length))} title="Cambiar nombre" aria-label="Cambiar nombre"
          data-testid={`rename-btn-${file.stored_name}`} className="shrink-0 text-slate-400 hover:text-[#0284C7] transition-colors p-2 -my-1">
          <Pencil size={13} />
        </button>
      </div>
    );
  return (
    <form onSubmit={save} className="flex items-center gap-1 min-w-0 flex-1 basis-full sm:basis-0">
      <input autoFocus value={value} maxLength={110} onChange={(e) => setValue(e.target.value)} data-testid={`rename-input-${file.stored_name}`}
        className="flex-1 min-w-0 border border-slate-300 focus:border-[#0284C7] outline-none px-2 py-1 text-xs bg-white" />
      <span className="text-[11px] text-slate-400">{ext}</span>
      <button type="submit" disabled={busy || value.trim().length < 4} title="Guardar" aria-label="Guardar nombre" data-testid={`rename-save-${file.stored_name}`} className="shrink-0 text-emerald-600 disabled:opacity-40 p-2">
        {busy ? <Loader2 size={13} className="animate-spin" /> : <Check size={13} />}
      </button>
      <button type="button" onClick={() => setValue(null)} title="Cancelar" aria-label="Cancelar" data-testid={`rename-cancel-${file.stored_name}`} className="shrink-0 text-slate-400 hover:text-red-600 p-2">
        <X size={13} />
      </button>
    </form>
  );
};

export const CaseUploads = ({ caseId, open, onOpenChange, onChanged }) => {
  const [files, setFiles] = useState(null);
  const [progress, setProgress] = useState(null);
  const [failed, setFailed] = useState([]);
  const inputRef = useRef(null);

  const load = useCallback(async () => {
    try {
      const { data } = await api.get(`/cases/${caseId}/file-index`);
      setFiles(data);
    } catch {
      setFiles([]);
    }
  }, [caseId]);

  useEffect(() => {
    if (open) load();
  }, [open, load]);

  const reading = (files || []).some((f) => f.status === "pendiente" || f.transcript === "pendiente");
  const transcribing = (files || []).filter((f) => f.transcript === "pendiente").length;
  const lastRef = useRef(0);
  useEffect(() => {
    if (transcribing < lastRef.current) onChanged?.();
    lastRef.current = transcribing;
  }, [transcribing, onChanged]);

  const transcribe = async (f) => {
    try {
      const { data } = await api.post(`/cases/${caseId}/transcribe`, { stored_name: f.stored_name });
      toast.success(data.message);
      await load();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };
  useEffect(() => {
    if (!open || !reading) return undefined;
    const timer = setInterval(load, 4000);
    return () => clearInterval(timer);
  }, [open, reading, load]);

  const upload = async (picked) => {
    const batchId = `lote-${Date.now().toString(36)}`;
    const errors = [];
    for (let i = 0; i < picked.length; i++) {
      const step = (part) => setProgress({ done: i, total: picked.length, name: picked[i].name, part });
      step(0);
      if (picked[i].size > MAX_UPLOAD) {
        errors.push({ name: picked[i].name, error: "Supera los 500 MB" });
        continue;
      }
      try {
        await uploadCaseFile(caseId, picked[i], batchId, step);
      } catch (err) {
        errors.push({ name: picked[i].name, error: formatApiErrorDetail(err.response?.data?.detail) });
        if (err.response?.status === 413 || err.response?.status === 402) break;
      }
    }
    setProgress(null);
    setFailed(errors);
    const ok = picked.length - errors.length;
    if (ok > 0) toast.success(`${ok} archivo${ok === 1 ? "" : "s"} añadido${ok === 1 ? "" : "s"} al expediente`);
    await load();
    onChanged?.();
  };

  const ready = (files || []).filter((f) => f.status !== "pendiente").length;

  return (
    <Dialog open={open} onOpenChange={(v) => !progress && onOpenChange(v)}>
      <DialogContent className="sm:max-w-xl max-h-[90dvh] overflow-y-auto" data-testid="case-uploads-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">Archivos del expediente</DialogTitle>
          <DialogDescription>
            Sube todo tu expediente de una vez. El agente lee cada archivo, guarda su resumen y lo vuelve a consultar cuando tu pregunta lo
            necesita. Subirlos y su lectura inicial no consumen créditos. Los archivos pesados (hasta 500 MB) se suben por partes, y puedes cambiar
            el nombre de cualquier archivo con el lápiz.
          </DialogDescription>
        </DialogHeader>

        <input
          ref={inputRef}
          type="file"
          multiple
          accept={ACCEPT}
          className="hidden"
          data-testid="case-uploads-input"
          onChange={(e) => {
            const picked = Array.from(e.target.files);
            e.target.value = "";
            if (picked.length) upload(picked);
          }}
        />
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          disabled={!!progress}
          data-testid="case-uploads-btn"
          className="w-full inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors"
        >
          {progress ? <Loader2 className="animate-spin" size={15} /> : <UploadCloud size={15} />}
          {progress ? `Subiendo ${progress.done + 1} de ${progress.total}…` : "Seleccionar archivos"}
        </button>
        {progress && (
          <div data-testid="case-uploads-progress">
            <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
              <div className="h-full bg-[#0284C7] transition-[width]" style={{ width: `${Math.round(((progress.done + progress.part) / progress.total) * 100)}%` }} />
            </div>
            <p className="text-[11px] text-slate-500 mt-1.5 truncate">{progress.name}{progress.part > 0 && progress.part < 1 ? ` · subiendo por partes ${Math.round(progress.part * 100)}%` : ""}</p>
          </div>
        )}
        {failed.length > 0 && (
          <ul className="bg-red-50 border border-red-200 p-3 space-y-1" data-testid="case-uploads-errors">
            {failed.map((f) => (
              <li key={f.name} className="text-xs text-red-700"><b>{f.name}:</b> {f.error}</li>
            ))}
          </ul>
        )}

        {!files ? (
          <p className="text-xs text-slate-400">Cargando…</p>
        ) : files.length === 0 ? (
          <p className="text-xs text-slate-500 py-4 text-center" data-testid="case-uploads-empty">Aún no hay archivos en este expediente.</p>
        ) : (
          <>
            <p className="text-xs text-slate-500" data-testid="case-uploads-count">
              {files.length} archivo{files.length === 1 ? "" : "s"} · {ready} procesado{ready === 1 ? "" : "s"}
              {reading ? " · la lectura continúa aunque cierres esta ventana" : ""}
            </p>
            <ul className="divide-y divide-slate-100 max-h-[40vh] overflow-y-auto" data-testid="case-uploads-list">
              {files.map((f) => {
                const s = STATUS[f.status] || STATUS.pendiente;
                return (
                  <li key={f.stored_name} className="py-2.5" data-testid={`case-upload-${f.stored_name}`}>
                    <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
                      <FileName caseId={caseId} file={f} onRenamed={async () => { await load(); onChanged?.(); }} />
                      <span className={`shrink-0 inline-flex items-center gap-1 text-[11px] font-semibold ${s.cls}`}>
                        <s.Icon size={11} className={f.status === "pendiente" ? "animate-spin" : ""} /> {s.label}
                      </span>
                    </div>
                    {f.resumen && <p className="text-[11px] text-slate-500 mt-0.5 leading-relaxed">{f.tipo ? `${f.tipo}. ` : ""}{f.resumen}</p>}
                    {/^(audio|video)\//.test(f.mime_type || "") && (
                      <button type="button" disabled={f.transcript === "pendiente"} onClick={() => transcribe(f)} data-testid={`transcribe-btn-${f.stored_name}`}
                        className="mt-1 inline-flex items-center gap-1 text-[11px] font-semibold text-[#0284C7] hover:underline disabled:opacity-60 disabled:no-underline">
                        {f.transcript === "pendiente" ? <Loader2 size={11} className="animate-spin" /> : <AudioLines size={11} />}
                        {f.transcript === "pendiente" ? "Transcribiendo…" : f.transcript === "listo" ? "Transcribir de nuevo (ya está en el chat)" : f.transcript === "error" ? "No se pudo transcribir. Reintentar" : "Transcribir con minuto y segundo"}
                      </button>
                    )}
                  </li>
                );
              })}
            </ul>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
};
