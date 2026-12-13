import { useEffect, useState } from "react";
import { FileText, Download, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api } from "@/lib/api";
import { downloadFromApi } from "@/lib/download";
import { fmtDate } from "@/components/consulting/caseMeta";

const docKey = (d) => `${d.message_id}-${d.doc_index}`;

export const CaseLibraryDialog = ({ open, onOpenChange, caseId }) => {
  const [docs, setDocs] = useState(null);
  const [busy, setBusy] = useState(null);

  useEffect(() => {
    if (!open) return;
    setDocs(null);
    api
      .get(`/cases/${caseId}/documents`)
      .then(({ data }) => setDocs(data))
      .catch(() => {
        toast.error("No se pudo cargar la biblioteca de documentos");
        setDocs([]);
      });
  }, [open, caseId]);

  const download = async (doc, format = "pdf") => {
    setBusy(docKey(doc));
    try {
      await downloadFromApi(`/cases/${caseId}/export-pdf`, {
        method: "POST",
        body: { message_id: doc.message_id, only_document: true, doc_index: doc.doc_index, format },
        fallback: `Documento_${doc.title.replace(/[^\w-]/g, "_").slice(0, 40)}.pdf`,
      });
      toast.success(`"${doc.title}" descargado en ${format === "docx" ? "Word" : "PDF"}`);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg" data-testid="library-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">Biblioteca de documentos</DialogTitle>
          <DialogDescription>
            Todos los documentos redactados por el consultor en este expediente, listos para descargar en PDF o en Word (editable).
          </DialogDescription>
        </DialogHeader>
        <div className="max-h-[50vh] overflow-y-auto -mx-1 px-1" data-testid="library-list">
          {!docs ? (
            <div className="py-10 flex justify-center">
              <Loader2 className="animate-spin text-[#0284C7]" size={20} />
            </div>
          ) : docs.length === 0 ? (
            <div className="py-10 text-center" data-testid="library-empty">
              <FileText className="mx-auto text-slate-300" size={32} strokeWidth={1.2} />
              <p className="text-xs text-slate-500 mt-3 max-w-xs mx-auto leading-relaxed">
                Aún no hay documentos redactados en este caso. Pídele al consultor que redacte una carta,
                denuncia, contrato o informe y aparecerá aquí automáticamente.
              </p>
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {docs.map((d) => (
                <li key={docKey(d)} className="py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 sm:gap-3" data-testid={`library-doc-${docKey(d)}`}>
                  <div className="flex items-start gap-3 min-w-0">
                    <FileText className="text-[#0284C7] shrink-0 mt-0.5" size={18} strokeWidth={1.5} />
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-[#0F172A] sm:truncate">{d.title}</p>
                      <p className="text-[11px] text-slate-400 truncate">{d.preview}</p>
                      <p className="text-[10px] text-slate-400 mt-0.5">{fmtDate(d.created_at)}</p>
                    </div>
                  </div>
                  <div className="shrink-0 flex gap-2 pl-[30px] sm:pl-0">
                  <button
                    onClick={() => download(d, "docx")}
                    disabled={busy === docKey(d)}
                    data-testid={`library-download-word-${docKey(d)}`}
                    className="shrink-0 inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-50 text-slate-600 font-semibold px-3.5 py-2 rounded-full text-[11px] transition-colors"
                  >
                    <Download size={12} /> Word
                  </button>
                  <button
                    onClick={() => download(d)}
                    disabled={busy === docKey(d)}
                    data-testid={`library-download-${docKey(d)}`}
                    className="shrink-0 inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white font-semibold px-3.5 py-2 rounded-full text-[11px] transition-colors"
                  >
                    <Download size={12} />
                    {busy === docKey(d) ? "Descargando…" : "PDF"}
                  </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};
