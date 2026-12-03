import { useRef, useState } from "react";
import { FileText, Loader2, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { badgeCls } from "@/components/audits/auditMeta";

const ACCEPT = ".pdf,.png,.jpg,.jpeg,.webp,.csv,.txt,.xlsx,.xls";
const size = (b) => (b >= 1048576 ? `${(b / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);

const DocRow = ({ token, item, onPortal }) => {
  const input = useRef(null);
  const [progress, setProgress] = useState("");
  const key = item.id || "otros";

  const upload = async (e) => {
    const files = [...e.target.files];
    e.target.value = "";
    for (let i = 0; i < files.length; i += 1) {
      const fd = new FormData();
      fd.append("file", files[i]);
      fd.append("req_id", item.id);
      try {
        const { data } = await api.post(`/public/audit-intake/${token}/documents`, fd, {
          onUploadProgress: (ev) => setProgress(`Subiendo ${i + 1} de ${files.length} · ${Math.round((ev.loaded / (ev.total || files[i].size)) * 100)} %`),
        });
        onPortal(data.portal);
      } catch (err) {
        toast.error(formatApiErrorDetail(err.response?.data?.detail) || `No se pudo subir ${files[i].name}`);
      }
    }
    setProgress("");
  };
  const remove = async (f) => {
    if (!window.confirm(`¿Quitar «${f.filename}»?`)) return;
    try {
      const { data } = await api.delete(`/public/audit-intake/${token}/documents/${f.id}`);
      onPortal(data.portal);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };

  return (
    <li className="py-4" data-testid={`portal-doc-${key}`}>
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <p className="text-sm font-semibold text-[#0F172A] flex items-center gap-2 flex-wrap min-w-0">
          <span className="min-w-0">{item.name}</span>
          {item.id && <span className={`${badgeCls} ${item.received ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-700"}`} data-testid={`portal-doc-status-${key}`}>{item.received ? "Recibido" : "Pendiente"}</span>}
        </p>
        <input ref={input} type="file" multiple accept={ACCEPT} onChange={upload} className="hidden" data-testid={`portal-doc-input-${key}`} />
        <button type="button" disabled={!!progress} onClick={() => input.current.click()} data-testid={`portal-doc-upload-btn-${key}`} className="inline-flex items-center gap-1.5 border border-[#0284C7] text-[#0284C7] hover:bg-sky-50 disabled:opacity-60 font-semibold px-4 py-2 rounded-full text-xs transition-colors shrink-0">
          {progress ? <Loader2 size={13} className="animate-spin" /> : <Upload size={13} />} {progress || "Subir archivos"}
        </button>
      </div>
      {item.files.length > 0 && (
        <ul className="mt-2 space-y-1">
          {item.files.map((f) => (
            <li key={f.id} className="flex items-center gap-2 text-xs text-slate-600" data-testid={`portal-file-${f.id}`}>
              <FileText size={13} className="text-slate-400 shrink-0" />
              <span className="truncate min-w-0">{f.filename}</span>
              <span className="text-slate-400 shrink-0">{size(f.size)}</span>
              <button type="button" onClick={() => remove(f)} data-testid={`portal-file-remove-${f.id}`} title="Quitar" className="p-1 text-slate-400 hover:text-red-600 transition-colors shrink-0"><Trash2 size={13} /></button>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
};

export const PortalDocuments = ({ token, documents, onPortal }) => {
  const done = documents.items.filter((i) => i.received).length;
  return (
    <div className="bg-white border border-slate-200 p-4 sm:p-8" data-testid="portal-documents">
      <h2 className="font-heading font-bold text-lg text-[#0F172A]">Documentos para la auditoría</h2>
      <p className="text-sm text-slate-600 mt-2">
        {documents.items.length > 0
          ? <span data-testid="portal-docs-summary">{done} de {documents.items.length} documentos recibidos.</span>
          : "Pronto te indicaremos aquí la lista de documentos. Mientras tanto puedes subir lo que tengas."}{" "}
        Formatos: PDF, imágenes, Excel o CSV, hasta 20 MB por archivo.
      </p>
      <ul className="mt-3 divide-y divide-slate-200">
        {documents.items.map((item) => <DocRow key={item.id} token={token} item={item} onPortal={onPortal} />)}
        <DocRow token={token} item={{ id: "", name: "Otros documentos", files: documents.others }} onPortal={onPortal} />
      </ul>
    </div>
  );
};
