import { useEffect, useRef, useState } from "react";
import { Send, Paperclip, FileText, Loader2, X, Camera, Mic, Square } from "lucide-react";
import { toast } from "sonner";
import { ACCEPT } from "@/components/consulting/caseMeta";
import { formatApiErrorDetail } from "@/lib/api";
import { uploadCaseFile, MAX_UPLOAD, mb } from "@/lib/caseUpload";
import { useDictation, dictationSupported } from "@/hooks/useDictation";

const CHAT_FILE_MAX = 15 * 1024 * 1024;
const iconBtn = "shrink-0 text-slate-400 hover:text-[#0284C7] disabled:opacity-40 transition-colors p-2.5";
const MIC_TITLE = { idle: "Dictar por voz", listening: "Detener dictado", recording: "Detener y convertir a texto", processing: "Convirtiendo tu voz en texto…" };

export const CaseComposer = ({ chat, locked, caseId, onChanged }) => {
  const { prefill, setPrefill, pendingFiles, setPendingFiles, sending, sendDraft } = chat;
  const [input, setInput] = useState("");
  const submit = () => sendDraft(input) && setInput("");
  useEffect(() => {
    if (!prefill) return;
    setInput((prev) => prefill + prev);
    setPrefill(null);
    textRef.current?.focus();
  }, [prefill, setPrefill]);
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const baseRef = useRef("");
  const textRef = useRef(null);
  const small = window.innerWidth < 640;
  useEffect(() => {
    const el = textRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight + 2, 160)}px`;
  }, [input]);
  const [heavy, setHeavy] = useState(null);
  const dictation = useDictation({ caseId, onText: (text) => setInput(`${baseRef.current} ${text}`.trim()) });
  const dictating = dictation.state === "listening" || dictation.state === "recording";

  const uploadHeavy = async (files) => {
    for (const file of files) {
      if (file.size > MAX_UPLOAD) {
        toast.error(`${file.name} supera los 500 MB`);
        continue;
      }
      setHeavy({ name: file.name, pct: 0 });
      try {
        await uploadCaseFile(caseId, file, `lote-${Date.now().toString(36)}`, (part) => setHeavy({ name: file.name, pct: Math.round(part * 100) }));
        toast.success(`${file.name} (${mb(file.size)}) se guardó en Archivos del expediente. Si es un audio o video, transcríbelo desde Herramientas.`, { duration: 8000 });
      } catch (err) {
        toast.error(`${file.name}: ${formatApiErrorDetail(err.response?.data?.detail)}`);
      }
    }
    setHeavy(null);
    onChanged?.();
  };

  const pick = (e) => {
    const picked = Array.from(e.target.files);
    e.target.value = "";
    setPendingFiles([...pendingFiles, ...picked.filter((f) => f.size <= CHAT_FILE_MAX)]);
    const big = picked.filter((f) => f.size > CHAT_FILE_MAX);
    if (big.length) uploadHeavy(big);
  };

  const toggleMic = () => {
    if (!dictating) {
      baseRef.current = input.trim();
      dictation.start();
    } else dictation.stop();
  };

  return (
    <div className="shrink-0 bg-white border-t border-slate-200 px-2.5 pt-2.5 pb-[max(0.5rem,env(safe-area-inset-bottom))] sm:p-4">
      {heavy && (
        <div className="mb-2" data-testid="heavy-upload-progress">
          <p className="text-[11px] text-slate-500 truncate">Subiendo por partes {heavy.name}… {heavy.pct}%</p>
          <div className="h-1 bg-slate-200 rounded-full overflow-hidden mt-1">
            <div className="h-full bg-[#0284C7] transition-[width]" style={{ width: `${heavy.pct}%` }} />
          </div>
        </div>
      )}
      {dictating && (
        <p className="mb-2 inline-flex items-center gap-1.5 text-[11px] font-semibold text-red-600" data-testid="dictation-status">
          <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
          {dictation.state === "listening" ? "Escuchando… habla con normalidad" : "Grabando… toca el cuadrado para convertir tu voz en texto"}
        </p>
      )}
      {pendingFiles.length > 0 && (
        <div className="flex flex-wrap gap-2 mb-2" data-testid="pending-files">
          {pendingFiles.map((f, i) => (
            <span key={i} className="inline-flex items-center gap-1.5 max-w-full bg-sky-50 border border-sky-200 text-sky-800 text-xs px-3 py-1 rounded-full" title={f.name}>
              <FileText size={11} className="shrink-0" /> <span className="truncate">{f.name}</span>
              <button onClick={() => setPendingFiles(pendingFiles.filter((_, j) => j !== i))} data-testid={`remove-pending-file-${i}`} aria-label="Quitar archivo" className="shrink-0 p-1 -m-1">
                <X size={11} />
              </button>
            </span>
          ))}
        </div>
      )}
      <div className="flex flex-wrap sm:flex-nowrap items-end gap-x-1 gap-y-1 sm:gap-2">
        <input ref={fileInputRef} type="file" multiple accept={ACCEPT} className="hidden" data-testid="case-file-input" onChange={pick} />
        <input ref={cameraInputRef} type="file" accept="image/*" capture="environment" className="hidden" data-testid="case-camera-input" onChange={pick} />
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={sending || locked || !!heavy}
          data-testid="attach-file-btn"
          className={iconBtn}
          title="Adjuntar archivos (PDF, imágenes, Excel, audio, video)"
          aria-label="Adjuntar archivos"
        >
          <Paperclip size={18} />
        </button>
        <button
          onClick={() => cameraInputRef.current?.click()}
          disabled={sending || locked}
          data-testid="camera-btn"
          className={`${iconBtn} lg:hidden`}
          title="Tomar foto del documento"
          aria-label="Tomar foto del documento"
        >
          <Camera size={18} />
        </button>
        {dictationSupported() && (
          <button
            onClick={toggleMic}
            disabled={locked || dictation.state === "processing"}
            data-testid="dictation-btn"
            className={`${iconBtn} ${dictating ? "!text-red-600" : ""}`}
            title={MIC_TITLE[dictation.state]}
            aria-label={MIC_TITLE[dictation.state]}
          >
            {dictation.state === "processing" ? <Loader2 className="animate-spin" size={18} /> : dictating ? <Square size={18} fill="currentColor" /> : <Mic size={18} />}
          </button>
        )}
        <textarea
          ref={textRef}
          rows={small ? 1 : 2}
          value={input}
          disabled={locked}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
          placeholder={locked ? "Agrega créditos a tu saldo para continuar…" : small ? "Escribe tu consulta…" : "Consulta al abogado civil, penal y contador… (Enter para enviar)"}
          data-testid="case-chat-input"
          className="order-first sm:order-none basis-full sm:basis-0 flex-1 min-w-0 border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 sm:px-4 sm:py-3 text-base sm:text-sm transition-colors resize-none rounded-xl disabled:opacity-50 disabled:cursor-not-allowed"
        />
        <button
          onClick={submit}
          disabled={sending || locked || (!input.trim() && pendingFiles.length === 0)}
          data-testid="send-message-btn"
          aria-label="Enviar mensaje"
          className="shrink-0 ml-auto sm:ml-0 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-50 text-white p-3 rounded-full transition-colors"
        >
          {sending ? <Loader2 className="animate-spin" size={18} /> : <Send size={18} />}
        </button>
      </div>
    </div>
  );
};
