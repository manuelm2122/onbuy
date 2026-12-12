import { useCallback, useEffect, useRef, useState } from "react";
import { Copy, Link2, Loader2, MessageSquareText, Trash2, UploadCloud } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api, formatApiErrorDetail } from "@/lib/api";

const primary = "w-full inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors";
const fail = (err) => toast.error(formatApiErrorDetail(err.response?.data?.detail));

export const CaseWhatsappImport = ({ caseId, open, onOpenChange, onChanged }) => {
  const [busy, setBusy] = useState(false);
  const inputRef = useRef(null);

  const upload = async (file) => {
    setBusy(true);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const { data } = await api.post(`/cases/${caseId}/import-whatsapp`, fd);
      toast.success(
        `Chat importado: ${data.messages} mensajes${data.media ? ` y ${data.media} archivos` : ""}. El agente está extrayendo los hechos; aparecerán al final de la conversación.` +
          (data.truncated ? " El chat es muy largo: se analizó solo la primera parte." : ""),
      );
      onOpenChange(false);
      onChanged();
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={(v) => !busy && onOpenChange(v)}>
      <DialogContent className="sm:max-w-lg" data-testid="whatsapp-import-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl flex items-center gap-2"><MessageSquareText size={18} className="text-[#0284C7]" /> Importar chat de WhatsApp</DialogTitle>
          <DialogDescription>
            El agente lee la conversación, anota en tu cronología los hechos importantes (acuerdos, pagos, reconocimientos, amenazas) y guarda el chat como prueba. No consume créditos.
          </DialogDescription>
        </DialogHeader>
        <ol className="text-xs text-slate-600 space-y-1.5 list-decimal pl-4 leading-relaxed">
          <li>En WhatsApp abre el chat y toca el nombre del contacto o los tres puntos.</li>
          <li>Elige <b>Exportar chat</b> (en Android: Más → Exportar chat).</li>
          <li>Selecciona <b>Sin archivos</b> (obtienes un .txt) o <b>Incluir archivos</b> (obtienes un .zip de hasta 50 MB).</li>
          <li>Guarda el archivo y súbelo aquí.</li>
        </ol>
        <input ref={inputRef} type="file" accept=".txt,.zip" className="hidden" data-testid="whatsapp-import-input"
          onChange={(e) => { const f = e.target.files[0]; e.target.value = ""; if (f) upload(f); }} />
        <button type="button" disabled={busy} onClick={() => inputRef.current?.click()} data-testid="whatsapp-import-btn" className={primary}>
          {busy ? <Loader2 className="animate-spin" size={15} /> : <UploadCloud size={15} />} {busy ? "Importando…" : "Subir chat exportado (.txt o .zip)"}
        </button>
      </DialogContent>
    </Dialog>
  );
};

export const CaseShare = ({ caseId, open, onOpenChange }) => {
  const [share, setShare] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get(`/cases/${caseId}/share`).then(({ data }) => setShare(data)).catch(fail), [caseId]);

  useEffect(() => {
    if (open) {
      setShare(null);
      load();
    }
  }, [open, load]);

  const run = async (method) => {
    setBusy(true);
    try {
      const { data } = await api[method](`/cases/${caseId}/share`);
      setShare(data);
      toast.success(data.token ? "Enlace creado" : "Enlace anulado: ya no se puede abrir");
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  };
  const url = share?.token ? `${window.location.origin}/caso/compartido/${share.token}` : "";
  const copy = () => navigator.clipboard.writeText(url).then(() => toast.success("Enlace copiado")).catch(() => toast.info("Selecciona y copia el enlace"));

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg" data-testid="case-share-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl flex items-center gap-2"><Link2 size={18} className="text-[#0284C7]" /> Compartir con mi abogado</DialogTitle>
          <DialogDescription>
            Crea un enlace de solo lectura para el abogado de tu preferencia. Verá el resumen del caso, la ruta, la cronología, los plazos, los pagos y deudas,
            los documentos redactados y tus archivos. No ve la conversación con el agente, no puede cambiar nada y no necesita cuenta.
          </DialogDescription>
        </DialogHeader>
        {!share ? (
          <div className="py-6 flex justify-center"><Loader2 className="animate-spin text-[#0284C7]" size={20} /></div>
        ) : share.token ? (
          <div className="space-y-3">
            <div className="flex gap-2">
              <input readOnly value={url} onFocus={(e) => e.target.select()} data-testid="case-share-url" className="flex-1 min-w-0 border border-slate-300 px-3 py-2 text-xs bg-slate-50 text-slate-700" />
              <button type="button" onClick={copy} data-testid="case-share-copy-btn" className="shrink-0 inline-flex items-center gap-1.5 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-4 rounded-full text-xs transition-colors"><Copy size={12} /> Copiar</button>
            </div>
            <p className="text-[11px] text-slate-500" data-testid="case-share-expiry">
              Válido hasta el {new Date(share.expires_at).toLocaleDateString("es-PE")}. Cualquier persona con el enlace puede ver el expediente: envíalo solo a quien confíes.
            </p>
            <button type="button" disabled={busy} onClick={() => run("delete")} data-testid="case-share-revoke-btn" className="inline-flex items-center gap-1.5 text-xs font-semibold text-red-600 hover:underline disabled:opacity-50"><Trash2 size={12} /> Anular enlace</button>
          </div>
        ) : (
          <button type="button" disabled={busy} onClick={() => run("post")} data-testid="case-share-create-btn" className={primary}>
            {busy ? <Loader2 className="animate-spin" size={15} /> : <Link2 size={15} />} Crear enlace (válido 30 días)
          </button>
        )}
      </DialogContent>
    </Dialog>
  );
};
