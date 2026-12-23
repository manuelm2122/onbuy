import { useRef, useState } from "react";
import { Loader2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { uploadCaseFile, MAX_UPLOAD, mb } from "@/lib/caseUpload";
import { ACCEPT } from "@/components/consulting/caseMeta";

export const AnnexUpload = ({ caseId, messageId, index, onDone }) => {
  const input = useRef(null);
  const [progress, setProgress] = useState(null);

  const pick = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > MAX_UPLOAD) return toast.error(`El archivo supera el máximo de ${mb(MAX_UPLOAD)}.`);
    setProgress(0);
    try {
      const saved = await uploadCaseFile(caseId, file, `anexo-${Date.now().toString(36)}`, setProgress);
      await api.put(`/cases/${caseId}/messages/${messageId}/annexes/${index}`, { stored_name: saved.stored_name });
      toast.success(`«${file.name}» quedó guardado en tu biblioteca.`);
      onDone?.();
    } catch (err) {
      toast.error(err.response ? formatApiErrorDetail(err.response.data?.detail) : err.message);
    } finally {
      setProgress(null);
    }
  };

  const busy = progress !== null;
  return (
    <>
      <input ref={input} type="file" accept={ACCEPT} className="hidden" onChange={pick} data-testid={`annex-upload-input-${messageId}-${index}`} />
      <button type="button" onClick={() => input.current?.click()} disabled={busy} data-testid={`annex-upload-btn-${messageId}-${index}`}
        className="shrink-0 inline-flex items-center gap-1.5 bg-amber-500 hover:bg-amber-600 disabled:opacity-60 text-white font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors">
        {busy ? <Loader2 size={11} className="animate-spin" /> : <Upload size={11} />}
        {busy ? (progress > 0 ? `Subiendo ${Math.round(progress * 100)}%` : "Subiendo…") : "Subir ahora"}
      </button>
    </>
  );
};
