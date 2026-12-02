import { useRef } from "react";
import { Send, Paperclip, FileText, Loader2, X } from "lucide-react";
import { ACCEPT } from "@/components/consulting/caseMeta";

export const CaseComposer = ({ chat, locked }) => {
  const { input, setInput, pendingFiles, setPendingFiles, sending, sendMessage } = chat;
  const fileInputRef = useRef(null);

  return (
    <div className="bg-white border-t border-slate-200 p-2.5 sm:p-4">
      {pendingFiles.length > 0 && (
        <div className="flex flex-wrap gap-2 mb-2" data-testid="pending-files">
          {pendingFiles.map((f, i) => (
            <span key={i} className="inline-flex items-center gap-1.5 bg-sky-50 border border-sky-200 text-sky-800 text-xs px-3 py-1 rounded-full">
              <FileText size={11} /> {f.name}
              <button onClick={() => setPendingFiles(pendingFiles.filter((_, j) => j !== i))} data-testid={`remove-pending-file-${i}`}>
                <X size={11} />
              </button>
            </span>
          ))}
        </div>
      )}
      <div className="flex items-end gap-2">
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={ACCEPT}
          className="hidden"
          data-testid="case-file-input"
          onChange={(e) => {
            setPendingFiles([...pendingFiles, ...Array.from(e.target.files)]);
            e.target.value = "";
          }}
        />
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={sending || locked}
          data-testid="attach-file-btn"
          className="shrink-0 text-slate-400 hover:text-[#0284C7] disabled:opacity-40 transition-colors p-2.5"
          title="Adjuntar archivos (PDF, imágenes, Excel, audio, video)"
        >
          <Paperclip size={18} />
        </button>
        <textarea
          rows={2}
          value={input}
          disabled={locked}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              sendMessage();
            }
          }}
          placeholder={locked ? "Habilita el chat o agrega créditos para continuar…" : "Consulta al abogado civil, penal y contador… (Enter para enviar)"}
          data-testid="case-chat-input"
          className="flex-1 min-w-0 border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 sm:px-4 sm:py-3 text-sm transition-colors resize-none rounded-xl disabled:opacity-50 disabled:cursor-not-allowed"
        />
        <button
          onClick={sendMessage}
          disabled={sending || locked || (!input.trim() && pendingFiles.length === 0)}
          data-testid="send-message-btn"
          className="shrink-0 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white p-3 rounded-full transition-colors"
        >
          {sending ? <Loader2 className="animate-spin" size={18} /> : <Send size={18} />}
        </button>
      </div>
    </div>
  );
};
