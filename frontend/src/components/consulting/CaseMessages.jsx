import { useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { downloadFromApi } from "@/lib/download";
import { CaseAgentStatus } from "@/components/CaseAgentStatus";
import { CaseMessage } from "@/components/consulting/CaseMessage";
import { ProposalCards } from "@/components/consulting/ProposalCards";

export const CaseMessages = ({ store, chat, proposals, isAdmin }) => {
  const { selected, messages, hasMore, loadingOlder, loadOlder, keepScrollRef } = store;
  const [exporting, setExporting] = useState(null);
  const bottomRef = useRef(null);

  useEffect(() => {
    if (keepScrollRef.current) {
      keepScrollRef.current = false;
      return;
    }
    const last = messages[messages.length - 1];
    const answer = last?.role === "assistant" ? document.querySelector(`[data-testid="case-message-${last.id}"]`) : null;
    const box = bottomRef.current?.parentElement;
    if (!box) return;
    const top = answer ? answer.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop - 8 : box.scrollHeight;
    box.scrollTo({ top, behavior: "smooth" });
  }, [messages, chat.sending, keepScrollRef]);

  const ids = new Set(messages.map((m) => m.id));
  const lastChat = [...messages].reverse().find((m) => !m.kind);
  const quickId = !chat.sending && lastChat?.role === "assistant" ? lastChat.id : null;
  const loose = proposals.items.filter((p) => !ids.has(p.message_id) && (!p.message_id || !hasMore));

  const exportPdf = async (messageId, onlyDocument = false, format = "pdf") => {
    setExporting(messageId);
    try {
      await downloadFromApi(`/cases/${selected.id}/export-pdf`, {
        method: "POST",
        body: { message_id: messageId, only_document: onlyDocument, format },
        fallback: `Consultoria_${selected.title.replace(/[^\w-]/g, "_").slice(0, 40)}.${format}`,
      });
      toast.success(format === "docx" ? "Descargado en Word" : onlyDocument ? "Documento limpio descargado en PDF" : "PDF descargado");
    } catch (err) {
      toast.error(err.message);
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="flex-1 min-h-0 overflow-y-auto overscroll-contain p-2.5 sm:p-5 space-y-4" data-testid="case-messages">
      {messages.length === 0 && (
        <div className="text-center py-10" data-testid="empty-case-messages">
          <p className="text-sm text-slate-400">Escribe tu consulta o adjunta documentos para empezar el expediente.</p>
        </div>
      )}
      {hasMore && (
        <div className="text-center">
          <button
            onClick={loadOlder}
            disabled={loadingOlder}
            data-testid="load-older-messages-btn"
            className="inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-50 text-slate-500 font-semibold px-4 py-1.5 rounded-full text-[11px] transition-colors"
          >
            {loadingOlder && <Loader2 className="animate-spin" size={11} />} Ver mensajes anteriores
          </button>
        </div>
      )}
      {messages.map((m) => (
        <CaseMessage
          isAdmin={isAdmin}
          onQuick={m.id === quickId ? chat.sendMessage : null}
          key={m.id}
          m={m}
          caseId={selected.id}
          onExport={exportPdf}
          exporting={exporting}
          onRetry={chat.retryMessage}
          onReport={chat.reportFailure}
          onReread={chat.rereadFiles}
          onRefresh={store.refresh}
          proposals={proposals}
        />
      ))}
      <ProposalCards items={loose} actions={proposals} title="El agente ordenó tu expediente" />
      {chat.sending && messages[messages.length - 1]?.role !== "assistant" && <CaseAgentStatus writing={chat.writing} />}
      <div ref={bottomRef} />
    </div>
  );
};
