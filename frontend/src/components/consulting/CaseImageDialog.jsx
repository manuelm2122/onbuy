import { useState } from "react";
import { ImagePlus, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api, formatApiErrorDetail } from "@/lib/api";

export const CaseImageDialog = ({ open, onOpenChange, caseId, isAdmin, credits, onDone }) => {
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post(`/cases/${caseId}/generate-image`, { prompt });
      toast.success("Imagen generada y añadida al caso");
      onOpenChange(false);
      setPrompt("");
      onDone();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">Generar imagen con IA</DialogTitle>
          <DialogDescription>
            Describe la imagen (diagrama, esquema, ilustración) y Gemini la creará dentro del caso.{!isAdmin && <span data-testid="image-cost-note"> Cada imagen gasta {credits || "algunos"} créditos de tu chat. También puedes pedírsela al agente en el chat.</span>}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-4 mt-2">
          <textarea
            required
            rows={4}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Ej.: Diagrama del flujo de fondos entre la cuenta del condominio y el proveedor…"
            data-testid="image-prompt-input"
            className="w-full border border-slate-300 focus:border-[#0284C7] outline-none px-4 py-3 text-sm transition-colors resize-none"
          />
          <button
            type="submit"
            disabled={busy}
            data-testid="image-generate-submit-btn"
            className="w-full inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors"
          >
            {busy ? <Loader2 className="animate-spin" size={15} /> : <ImagePlus size={15} />}
            {busy ? "Generando imagen…" : "Generar imagen"}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  );
};
