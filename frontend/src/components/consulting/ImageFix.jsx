import { useState } from "react";
import { Loader2, Wand2 } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";

export const ImageFix = ({ caseId, messageId, storedName, credits, isAdmin, onDone }) => {
  const [open, setOpen] = useState(false);
  const [change, setChange] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post(`/cases/${caseId}/generate-image`, { prompt: change, base: storedName });
      toast.success("Imagen corregida y añadida al chat");
      setOpen(false);
      setChange("");
      onDone();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail) || "No se pudo corregir la imagen");
    } finally {
      setBusy(false);
    }
  };

  if (!open)
    return (
      <button type="button" onClick={() => setOpen(true)} data-testid={`fix-image-btn-${messageId}`}
        className="mt-3 inline-flex items-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-500 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors">
        <Wand2 size={11} /> Corregir imagen
      </button>
    );
  return (
    <form onSubmit={submit} className="mt-3 space-y-2" data-testid={`fix-image-form-${messageId}`}>
      <textarea
        required
        minLength={3}
        rows={2}
        autoFocus
        value={change}
        onChange={(e) => setChange(e.target.value)}
        placeholder="¿Qué quieres cambiar? Ej.: corrige el monto a S/ 8,500 y quita el recuadro repetido"
        data-testid={`fix-image-input-${messageId}`}
        className="w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2 text-sm bg-white text-slate-800 transition-colors resize-y"
      />
      {!isAdmin && credits && <p className="text-[11px] font-semibold text-amber-700" data-testid={`fix-image-cost-${messageId}`}>La corrección crea una imagen nueva y gasta {credits} créditos de tu chat. La imagen anterior se conserva.</p>}
      <div className="flex flex-wrap gap-2">
        <button type="submit" disabled={busy} data-testid={`fix-image-submit-${messageId}`}
          className="inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold px-3.5 py-1.5 rounded-full text-[11px] transition-colors">
          {busy ? <Loader2 size={11} className="animate-spin" /> : <Wand2 size={11} />} {busy ? "Corrigiendo imagen…" : "Corregir imagen"}
        </button>
        <button type="button" disabled={busy} onClick={() => setOpen(false)} data-testid={`fix-image-cancel-${messageId}`}
          className="inline-flex items-center border border-slate-300 text-slate-500 hover:text-slate-800 font-semibold px-3 py-1.5 rounded-full text-[11px] transition-colors">
          Cancelar
        </button>
      </div>
    </form>
  );
};
