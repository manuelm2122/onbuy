import { useState } from "react";
import { AlertCircle, Download, FolderArchive, FileText, FileUp, Loader2, Paperclip } from "lucide-react";
import { toast } from "sonner";
import { downloadFromApi } from "@/lib/download";
import { AnnexUpload } from "@/components/consulting/AnnexUpload";

const dl = "shrink-0 inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-50 text-slate-600 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors";

export const AnnexList = ({ annexes, caseId, messageId, onChanged }) => {
  const [busy, setBusy] = useState(null);

  const download = async (a, i, format = "pdf") => {
    setBusy(i);
    try {
      if (a.type === "file") await downloadFromApi(`/cases/${caseId}/files/${a.stored_name}`, { fallback: a.name });
      else await downloadFromApi(`/cases/${caseId}/export-pdf`, {
        method: "POST",
        body: { message_id: a.message_id, only_document: true, doc_index: a.doc_index, format },
        fallback: `${a.name.replace(/[^\w-]/g, "_").slice(0, 40)}.${format}`,
      });
    } catch (err) {
      toast.error(err.message === "Archivo no encontrado" ? "Este archivo ya no está en tu biblioteca." : err.message);
    } finally {
      setBusy(null);
    }
  };

  const keys = annexes.filter((a) => a.type !== "missing").map((a) => (a.type === "file" ? `f:${a.stored_name}` : `d:${a.message_id}:${a.doc_index}`));
  const downloadAll = async () => {
    setBusy("all");
    try {
      await downloadFromApi(`/cases/${caseId}/library/zip`, { method: "POST", body: { keys }, fallback: "Adjuntos.zip" });
    } catch (err) {
      toast.error(err.message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="mt-3 border border-slate-200 rounded-lg bg-slate-50 p-3" data-testid={`annex-list-${messageId}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-700">
          <Paperclip size={12} className="text-[#0284C7]" /> Adjuntos para este trámite
        </p>
        {keys.length > 1 && (
          <button onClick={downloadAll} disabled={busy !== null} data-testid={`annex-download-all-${messageId}`}
            className="inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors">
            {busy === "all" ? <Loader2 size={11} className="animate-spin" /> : <FolderArchive size={11} />} Descargar todos (ZIP)
          </button>
        )}
      </div>
      <ul className="mt-2 space-y-2">
        {annexes.map((a, i) => {
          const Icon = a.type === "missing" ? AlertCircle : a.type === "doc" ? FileText : FileUp;
          return (
            <li key={i} className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 bg-white border border-slate-200 rounded-md px-3 py-2" data-testid={`annex-item-${messageId}-${i}`}>
              <div className="flex items-start gap-2 min-w-0 flex-1 basis-[180px]">
                <Icon size={14} className={`shrink-0 mt-0.5 ${a.type === "missing" ? "text-amber-600" : "text-[#0284C7]"}`} />
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-[#0F172A] break-words">{a.name}</p>
                  {a.type === "missing" && <p className="text-[11px] text-amber-700 mt-0.5" data-testid={`annex-missing-${messageId}-${i}`}>No está en tu biblioteca. Consíguelo y súbelo aquí mismo.</p>}
                  {a.wanted && <p className="text-[11px] text-emerald-700 mt-0.5" data-testid={`annex-uploaded-${messageId}-${i}`}>Subido para: {a.wanted}</p>}
                </div>
              </div>
              {a.type === "missing" && <AnnexUpload caseId={caseId} messageId={messageId} index={i} onDone={onChanged} />}
              {a.type !== "missing" && (
                <div className="flex gap-1.5">
                  <button onClick={() => download(a, i)} disabled={busy === i} data-testid={`annex-download-${messageId}-${i}`} className={dl}>
                    {busy === i ? <Loader2 size={11} className="animate-spin" /> : <Download size={11} />} {a.type === "doc" ? "PDF" : "Descargar"}
                  </button>
                  {a.type === "doc" && <button onClick={() => download(a, i, "docx")} disabled={busy === i} data-testid={`annex-download-word-${messageId}-${i}`} className={dl}><Download size={11} /> Word</button>}
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
};
