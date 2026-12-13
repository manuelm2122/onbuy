import { useEffect, useState } from "react";
import { Download, FileText, FlaskConical } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { downloadFromApi } from "@/lib/download";

const SAMPLE_CATS = { estado_cuenta: "Estado de cuenta", factura: "Factura", recibo: "Recibos", presupuesto: "Presupuesto", otro: "Otro" };

export const AuditSamples = () => {
  const [samples, setSamples] = useState([]);
  const [busy, setBusy] = useState(null);

  useEffect(() => {
    api.get("/samples").then(({ data }) => setSamples(data)).catch(() => toast.error("No se pudieron cargar los archivos de ejemplo"));
  }, []);

  const download = async (filename) => {
    setBusy(filename);
    try {
      await downloadFromApi(`/samples/${encodeURIComponent(filename)}`, { fallback: filename });
      toast.success(`${filename} descargado`);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <>
      <div className="bg-sky-50 border border-sky-200 p-6 flex items-start gap-4 mb-6" data-testid="samples-info-banner">
        <FlaskConical className="text-[#0284C7] shrink-0 mt-0.5" size={22} strokeWidth={1.5} />
        <div>
          <h3 className="font-heading font-bold text-[#0F172A] text-sm">Kit de prueba: Condominio Los Álamos (Enero 2025)</h3>
          <p className="text-xs text-slate-600 leading-relaxed mt-2">
            Documentos ficticios generados con IA para que pruebes el flujo completo de auditoría. Incluyen <b>irregularidades intencionales</b> — un pago
            duplicado, un retiro en efectivo sin sustento y una factura pagada por un monto mayor — que la IA debería detectar. Descárgalos, crea una
            auditoría (período: Enero 2025), súbelos en la pestaña "Documentos" todos de una vez (la IA los clasifica automáticamente) y ejecuta el análisis.
          </p>
        </div>
      </div>
      <div className="bg-white border border-slate-200">
        <ul className="divide-y divide-slate-100" data-testid="samples-list">
          {samples.map((s) => (
            <li key={s.filename} className="px-4 sm:px-6 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 sm:gap-4" data-testid={`sample-item-${s.filename}`}>
              <div className="flex items-center gap-3 min-w-0">
                <FileText className="text-[#0284C7] shrink-0" size={20} strokeWidth={1.5} />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-[#0F172A] truncate">{s.filename}</p>
                  <p className="text-xs text-slate-400 break-words">{s.description}</p>
                </div>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                <span className="hidden sm:inline-flex text-[11px] font-semibold px-2.5 py-1 rounded-full bg-slate-100 text-slate-600">{SAMPLE_CATS[s.category] || "Otro"}</span>
                <button onClick={() => download(s.filename)} disabled={busy === s.filename} data-testid={`download-sample-${s.filename}`} className="inline-flex items-center gap-2 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-50 text-slate-600 font-semibold px-4 py-2 rounded-full text-xs transition-colors">
                  <Download size={14} /> {busy === s.filename ? "Descargando…" : "Descargar"}
                </button>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </>
  );
};
