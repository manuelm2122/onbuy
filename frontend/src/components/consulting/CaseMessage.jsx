import { memo } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { FileText, Download, Lightbulb, RotateCcw } from "lucide-react";
import { BACKEND_URL } from "@/lib/api";
import { DeliveryStatus, CitationCheck } from "@/components/CaseMessageExtras";
import { ProposalCards } from "@/components/consulting/ProposalCards";
import { AnnexList } from "@/components/consulting/AnnexList";
import { ImageFix } from "@/components/consulting/ImageFix";

const AttachmentChip = ({ att, caseId }) => {
  const url = `${BACKEND_URL}/api/cases/${caseId}/files/${att.stored_name}`;
  if (att.mime_type?.startsWith("image/")) {
    return (
      <a href={url} target="_blank" rel="noreferrer" data-testid={`attachment-image-${att.stored_name}`}>
        <img src={url} alt={att.filename} loading="lazy" decoding="async" className="max-h-64 max-w-full rounded border border-slate-200 mt-2" />
      </a>
    );
  }
  return (
    <a
      href={url}
      target="_blank"
      rel="noreferrer"
      data-testid={`attachment-file-${att.stored_name}`}
      title={att.filename}
      className="inline-flex items-center gap-1.5 max-w-full bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium px-3 py-1.5 rounded-full mt-2 mr-2 transition-colors"
    >
      <FileText size={12} className="shrink-0" /> <span className="truncate">{att.filename}</span>
    </a>
  );
};

const PLUGINS = [remarkGfm];
const MD = { table: ({ node, ...props }) => <div className="case-md-table"><table {...props} /></div> };

const cleanContent = (text) =>
  (text || "")
    .replace(/<<<DOCUMENTO:\s*(.*?)>>>/g, "\n---\n### $1\n")
    .replace(/<<<FIN_DOCUMENTO>>>/g, "\n---\n")
    .replace(/<<<IMAGEN_(PEDIDA|SUGERIDA):[\s\S]*?(>>>|$)/g, "")
    .replace(/<<<ADJUNTOS:[\s\S]*?(>>>|$)/g, "")
    .replace(/<<<SUGERENCIAS:[\s\S]*?(>>>|$)/g, "");

const MessageBody = memo(({ content }) => (
  <div className="markdown-report case-md text-sm overflow-x-auto">
    <ReactMarkdown remarkPlugins={PLUGINS} components={MD}>{cleanContent(content)}</ReactMarkdown>
  </div>
));
MessageBody.displayName = "MessageBody";

const SIMPLE = "Explícame tu última respuesta en palabras simples, sin términos legales, y dime en 3 pasos qué debo hacer ahora.";
const ghost = "inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-50 text-slate-500 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors";

const ExportButtons = ({ m, caseId, onExport, exporting, onQuick }) => (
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
    {m.has_document && (
      <button onClick={() => onExport(m.id, true, "docx")} disabled={exporting === m.id} data-testid={`export-document-word-btn-${m.id}`} className={ghost}>
        <FileText size={11} /> Documento en Word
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
    {!m.has_document && (
      <button onClick={() => onExport(m.id, false, "docx")} disabled={exporting === m.id} data-testid={`export-word-btn-${m.id}`} className={ghost}>
        <Download size={11} /> Word
      </button>
    )}
    {!m.kind && <CitationCheck caseId={caseId} message={m} />}
    {!m.kind && onQuick && (
      <button onClick={() => onQuick(SIMPLE)} data-testid={`explain-simple-btn-${m.id}`} className={ghost}>
        <Lightbulb size={11} /> Explícamelo simple
      </button>
    )}
  </div>
);

const usageText = (u, isAdmin) => {
  if (u.image) return `Esta imagen usó ${u.credits} créditos`;
  if (!isAdmin) {
    const files = [...(u.reread || []), ...(u.reread_free || [])];
    return `Esta respuesta usó ${u.credits} crédito${u.credits === 1 ? "" : "s"}${files.length ? ` · el agente volvió a leer: ${[...new Set(files)].join(", ")}` : ""}`;
  }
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

export const CaseMessage = ({ m, caseId, onExport, exporting, onRetry, onReport, onReread, onRefresh, proposals, isAdmin, onQuick }) => {
  const isUser = m.role === "user";
  const saved = m.id && !String(m.id).startsWith("local-");
  const uploads = (m.attachments || []).filter((a) => a.kind === "upload");
  const picture = !isUser && (m.attachments || []).find((a) => a.kind === "generated" && a.mime_type?.startsWith("image/"));
  return (
    <div className={`flex flex-col ${isUser ? "items-end" : "items-start"}`} data-testid={`case-message-${m.id || "streaming"}`}>
      <div
        className={`max-w-[94%] sm:max-w-[85%] min-w-0 px-3.5 py-3 sm:px-5 sm:py-4 text-sm leading-relaxed ${
          isUser
            ? "bg-[#0F172A] text-white rounded-2xl rounded-br-sm"
            : "bg-white border border-slate-200 text-slate-800 rounded-2xl rounded-bl-sm"
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{m.content}</p>
        ) : (
          <MessageBody content={m.content} />
        )}
        {(m.attachments || []).map((a) => (
          <AttachmentChip key={a.stored_name} att={a} caseId={caseId} />
        ))}
        {!isUser && saved && m.annexes?.length > 0 && <AnnexList annexes={m.annexes} caseId={caseId} messageId={m.id} onChanged={onRefresh} />}
        {picture && saved && <div><ImageFix caseId={caseId} messageId={m.id} storedName={picture.stored_name} credits={proposals.image_credits} isAdmin={isAdmin} onDone={onRefresh} /></div>}
        {!isUser && saved && m.content && m.kind !== "welcome" && !picture && <ExportButtons m={m} caseId={caseId} onExport={onExport} exporting={exporting} onQuick={onQuick} />}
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
          {usageText(m.usage, isAdmin)}
        </p>
      )}
      {!isUser && onQuick && m.suggestions?.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5 max-w-[94%] sm:max-w-[85%]" data-testid="reply-suggestions">
          {m.suggestions.map((s, i) => (
            <button key={s} type="button" onClick={() => onQuick(s)} data-testid={`reply-suggestion-${i}`}
              className="text-left text-xs text-[#0284C7] border border-sky-200 bg-sky-50 hover:bg-sky-100 px-3 py-1.5 rounded-2xl transition-colors">
              {s}
            </button>
          ))}
        </div>
      )}
      {!isUser && saved && <ProposalCards items={proposals.items.filter((p) => p.message_id === m.id)} actions={proposals} />}
    </div>
  );
};
