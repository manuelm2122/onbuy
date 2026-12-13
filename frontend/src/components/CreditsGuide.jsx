import { useEffect, useState } from "react";
import { Coins, HelpCircle } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { api } from "@/lib/api";

const n = (v) => Number(v).toLocaleString("es-PE");

export const creditLines = (g) => [
  ["Pregunta corta", `Una pregunta breve con respuesta breve gasta unos ${g.examples.short} créditos.`],
  ["Análisis o documento redactado", `Analizar un PDF de una página o redactar una carta notarial gasta unos ${g.examples.document} créditos: la respuesta larga es lo que más pesa.`],
  ["Búsqueda de normativa", `Cada búsqueda en Google que haga el agente suma unos ${g.search_credits} créditos.`],
  ["Documentos PDF", `Cerca de 1 crédito por cada ${g.pdf_pages_per_credit} páginas, más el texto que contengan, porque el agente lee el documento completo.`],
  ["Fotos e imágenes", g.photos_per_credit > 1 ? `Cerca de 1 crédito por cada ${g.photos_per_credit} fotos.` : "Cerca de 1 crédito por foto."],
  ["Audios y videos", `Unos ${g.audio_credits_per_min} créditos por minuto de audio y ${g.video_credits_per_min} por minuto de video.`],
  ["Relectura de archivos", "Cuando el agente decide por su cuenta volver a leer un documento anterior para darte el dato exacto, esa relectura no te cuesta créditos. Si eres tú quien pide releer un archivo (escribiendo su nombre o con el botón «Releer estos archivos»), esa lectura sí cuenta como tokens leídos. Lo verás indicado debajo de la respuesta."],
  ["Subir tu expediente", "0 créditos: subir archivos y su lectura inicial corren por nuestra cuenta."],
  ["Imagen generada con IA", `${g.image_credits} créditos por imagen.`],
  ["Informe final", `Gasta más que un mensaje normal porque relee el expediente: en un caso pequeño ronda los ${g.examples.final_report} créditos, y crece con el tamaño del caso.`],
  ["Herramientas del expediente", "0 créditos: calculadoras, plazos, checklist, hechos, pagos, verificación de citas, expediente foliado y ZIP."],
];

export const CreditsGuide = ({ guide, dark = false }) => {
  if (!guide) return null;
  const text = dark ? "text-slate-300" : "text-slate-600";
  const strong = dark ? "text-white" : "text-[#0F172A]";
  return (
    <div data-testid="credits-guide">
      <p className={`text-xs leading-relaxed ${text}`}>
        La IA trabaja con <b className={strong}>tokens</b>: fragmentos de texto que lee y que escribe. 1 crédito equivale a unos{" "}
        <b className={strong}>{n(guide.read_tokens_per_credit)} tokens leídos</b>, y cada 1,000 tokens escritos cuestan unos{" "}
        <b className={strong}>{guide.credits_per_1k_written} créditos</b>. Por eso una respuesta corta gasta poco y un documento largo o un archivo pesado gastan más.
      </p>
      <ul className="mt-4 space-y-2.5">
        {creditLines(guide).map(([title, desc]) => (
          <li key={title} className={`text-xs leading-relaxed ${text}`}>
            <b className={strong}>{title}:</b> {desc}
          </li>
        ))}
      </ul>
      <p className={`mt-4 text-xs leading-relaxed ${text}`}>
        Las cifras son estimaciones calculadas con la tarifa actual del modelo de IA, no una promesa: en casos largos cada mensaje gasta algo más, porque el agente relee
        la conversación reciente. Tu gasto real aparece debajo de cada respuesta.
      </p>
    </div>
  );
};

export const CreditsGuideButton = ({ className = "" }) => {
  const [open, setOpen] = useState(false);
  const [guide, setGuide] = useState(null);

  useEffect(() => {
    if (open && !guide) api.get("/public/settings").then(({ data }) => setGuide(data.credit_guide)).catch(() => {});
  }, [open, guide]);

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        data-testid="credits-guide-btn"
        className={`inline-flex items-center gap-1 whitespace-nowrap text-[11px] font-semibold underline underline-offset-2 hover:text-[#0284C7] transition-colors ${className}`}
      >
        <HelpCircle size={12} /> ¿Cómo se gastan los créditos?
      </button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="sm:max-w-md max-h-[90dvh] overflow-y-auto" data-testid="credits-guide-dialog">
          <DialogHeader>
            <DialogTitle className="font-heading text-xl flex items-center gap-2">
              <Coins size={18} className="text-[#0284C7]" /> Cómo se gastan los créditos
            </DialogTitle>
            <DialogDescription>Pagas por el trabajo real que hace la IA en tu caso, no por cantidad de mensajes.</DialogDescription>
          </DialogHeader>
          {guide ? <CreditsGuide guide={guide} /> : <p className="text-xs text-slate-400">Cargando…</p>}
        </DialogContent>
      </Dialog>
    </>
  );
};
