import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Download, ExternalLink, Loader2 } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api } from "@/lib/api";
import { fetchApiBlob } from "@/lib/download";

const pill = "inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-600 font-semibold px-3 py-2 rounded-full text-[11px] transition-colors";
const MD = { table: ({ node, ...props }) => <div className="case-md-table"><table {...props} /></div> };

const Body = ({ item, view }) => {
  if (view.error) return <p className="py-12 text-center text-xs text-red-600" data-testid="library-preview-error">{view.error}</p>;
  if (view.loading) return <div className="py-16 flex justify-center"><Loader2 className="animate-spin text-[#0284C7]" size={22} /></div>;
  if (item.type === "doc")
    return <div className="themeable" data-testid="library-preview-text"><div className="markdown-report case-md text-sm px-1"><ReactMarkdown remarkPlugins={[remarkGfm]} components={MD}>{view.text}</ReactMarkdown></div></div>;
  if ((item.mime_type || "").startsWith("image/"))
    return <img src={view.url} alt={item.name} className="max-w-full mx-auto rounded border border-slate-200" data-testid="library-preview-image" />;
  if (navigator.pdfViewerEnabled === false)
    return (
      <div className="py-12 text-center" data-testid="library-preview-open">
        <p className="text-xs text-slate-500 max-w-xs mx-auto leading-relaxed">Este dispositivo no muestra PDF dentro de la página. Ábrelo en el visor de tu dispositivo, sin guardarlo.</p>
        <a href={view.url} target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-4 py-2.5 rounded-full text-xs transition-colors">
          <ExternalLink size={13} /> Abrir el PDF
        </a>
      </div>
    );
  return <iframe src={view.url} title={item.name} className="w-full h-full min-h-[60dvh] border border-slate-200 rounded bg-white" data-testid="library-preview-pdf" />;
};

export const LibraryPreview = ({ lib }) => {
  const item = lib.preview;
  const [view, setView] = useState({ loading: true });

  useEffect(() => {
    if (!item) return undefined;
    let url = null;
    let alive = true;
    setView({ loading: true });
    const run = async () => {
      try {
        if (item.type === "doc") {
          const { data } = await api.get(`/cases/${lib.caseId}/library/doc/${item.message_id}/${item.doc_index}`);
          if (alive) setView({ text: data.content });
        } else {
          const { blob } = await fetchApiBlob(`/cases/${lib.caseId}/files/${item.stored_name}`);
          url = URL.createObjectURL(new Blob([blob], { type: item.mime_type }));
          if (alive) setView({ url });
        }
      } catch {
        if (alive) setView({ error: "No se pudo abrir la vista previa. Prueba a descargarlo." });
      }
    };
    run();
    return () => {
      alive = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [item, lib.caseId]);

  return (
    <Dialog open={!!item} onOpenChange={(o) => !o && lib.setPreview(null)}>
      <DialogContent className="sm:max-w-4xl h-[92dvh] flex flex-col gap-3 overflow-hidden" data-testid="library-preview-dialog">
        {item && (
          <>
            <DialogHeader className="pr-6 text-left">
              <DialogTitle className="font-heading text-base sm:text-lg leading-snug break-words" data-testid="library-preview-title">{item.name}</DialogTitle>
              <DialogDescription>{item.type === "doc" ? "Documento redactado por el agente" : "Archivo subido al expediente"}</DialogDescription>
            </DialogHeader>
            <div className="flex flex-wrap gap-1.5">
              <button onClick={() => lib.download(item)} data-testid="library-preview-download" className={pill}><Download size={12} /> {item.type === "doc" ? "Descargar PDF" : "Descargar"}</button>
              {item.type === "doc" && <button onClick={() => lib.download(item, "docx")} data-testid="library-preview-download-word" className={pill}><Download size={12} /> Word</button>}
              {view.url && <a href={view.url} target="_blank" rel="noreferrer" data-testid="library-preview-newtab" className={pill}><ExternalLink size={12} /> Abrir en otra pestaña</a>}
            </div>
            <div className="flex-1 min-h-0 overflow-y-auto"><Body item={item} view={view} /></div>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
};
