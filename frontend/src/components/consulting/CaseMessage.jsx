import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { FileText, Download, RotateCcw } from "lucide-react";
import { BACKEND_URL } from "@/lib/api";
import { DeliveryStatus, CitationCheck } from "@/components/CaseMessageExtras";
import { ProposalCards } from "@/components/consulting/ProposalCards";

const AttachmentChip = ({ att, caseId }) => {
  const url = `${BACKEND_URL}/api/cases/${caseId}/files/${att.stored_name}`;
  if (att.mime_type?.startsWith("image/")) {
    return (
      <a href={url} target="_blank" rel="noreferrer" data-testid={`attachment-image-${att.stored_name}`}>
        <img src={url} alt={att.filename} className="max-h-64 rounded border border-slate-200 mt-2" />
      </a>
    );
  }
  return (
    <a
      href={url}
      target="_blank"
      rel="noreferrer"
      data-testid={`attachment-file-${att.stored_name}`}
      className="inline-flex items-center gap-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium px-3 py-1.5 rounded-full mt-2 mr-2 transition-colors"
    >
      <FileText size={12} /> {att.filename}
    </a>
  );
};

const cleanContent = (text) =>
  (text || "")
    .replace(/<<<DOCUMENTO:\s*(.*?)>>>/g, "\n---\n### $1\n")
    .replace(/<<<FIN_DOCUMENTO>>>/g, "\n---\n");

const ExportButtons = ({ m, caseId, onExport, exporting }) => (
  <div className="mt-3 flex flex-wrap gap-2">
    {m.has_document && (
      <button
        onClick={() => onExport(m.id, true)}
        disabled={exporting === m.id}
        data-testid={`export-document-btn-${m.id}`}
        className="inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white font-semibold px-3.5 py-1.5 rounded-full text-[11px] transition-colors"
      >
        <FileText size={11} />
        {exporting === m.id ? "Exportando…" : "Descargar documento (PDF)"}
      </button>
    )}
    <button
      onClick={() => onExport(m.id, false)}
      disabled={exporting === m.id}
      data-testid={`export-pdf-btn-${m.id}`}
      className="inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-50 text-slate-500 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors"
    >
      <Download size={11} />
      {m.has_document ? "Respuesta completa" : "Exportar PDF"}
    </button>
    {!m.kind && <CitationCheck caseId={caseId} message={m} />}
  </div>
);

const usageText = (u) => {
  if (u.image) return `Esta imagen usó ${u.credits} créditos`;
  const parts = [
    `Esta respuesta usó ${u.credits} crédito${u.credits === 1 ? "" : "s"}`,
    `${u.input_tokens.toLocaleString("es-PE")} tokens leídos`,
    `${u.output_tokens.toLocaleString("es-PE")} escritos`,
  ];
  if (u.searches) parts.push(`${u.searches} búsqueda${u.searches === 1 ? "" : "s"}`);
  if (u.reread?.length) parts.push(`releyó: ${u.reread.join(", ")}`);
  if (u.reread_free?.length) parts.push(`relectura automática sin costo: ${u.reread_free.join(", ")}`);
  return parts.join(" · ");
};

export const CaseMessage = ({ m, caseId, onExport, exporting, onRetry, onReport, onReread, proposals }) => {
  const isUser = m.role === "user";
  const saved = m.id && !String(m.id).startsWith("local-");
  const uploads = (m.attachments || []).filter((a) => a.kind === "upload");
  return (
    <div className={`flex flex-col ${isUser ? "items-end" : "items-start"}`} data-testid={`case-message-${m.id || "streaming"}`}>
      <div
        className={`max-w-[85%] min-w-0 px-5 py-4 text-sm leading-relaxed ${
          isUser
            ? "bg-[#0F172A] text-white rounded-2xl rounded-br-sm"
            : "bg-white border border-slate-200 text-slate-800 rounded-2xl rounded-bl-sm"
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{m.content}</p>
        ) : (
          <div className="markdown-report text-sm overflow-x-auto">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{cleanContent(m.content)}</ReactMarkdown>
          </div>
        )}
        {(m.attachments || []).map((a) => (
          <AttachmentChip key={a.stored_name} att={a} caseId={caseId} />
        ))}
        {!isUser && saved && m.content && <ExportButtons m={m} caseId={caseId} onExport={onExport} exporting={exporting} />}
      </div>
      {isUser && <DeliveryStatus m={m} onRetry={onRetry} onReport={onReport} />}
      {isUser && saved && uploads.length > 0 && (
        <button
          onClick={() => onReread(uploads)}
          data-testid={`reread-files-btn-${m.id}`}
          title="El agente vuelve a leer estos archivos en tu próximo mensaje. Consume créditos según su tamaño."
          className="mt-1.5 inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-[#0284C7] transition-colors"
        >
          <RotateCcw size={11} /> Releer estos archivos
        </button>
      )}
      {!isUser && m.usage?.credits > 0 && (
        <p className="mt-1.5 text-[11px] text-slate-400" data-testid={`message-credits-${m.id}`}>
          {usageText(m.usage)}
        </p>
      )}
      {!isUser && saved && <ProposalCards items={proposals.items.filter((p) => p.message_id === m.id)} actions={proposals} />}
    </div>
  );
};
