import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { CalendarClock, Check, Download, FileText, Loader2, Lock } from "lucide-react";
import { api, BACKEND_URL, formatApiErrorDetail } from "@/lib/api";

const fmt = (d) => (d || "").slice(0, 10).split("-").reverse().join("/");
const money = (v) => Number(v).toLocaleString("es-PE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const link = "inline-flex items-center gap-1 text-[11px] font-semibold text-[#0284C7] hover:underline";

const Section = ({ id, title, count, children }) => (
  <section className="bg-white border border-slate-200 p-5 sm:p-6" data-testid={`shared-${id}`}>
    <h2 className="font-heading font-bold text-[#0F172A] text-base">{title}{count != null && <span className="text-slate-400 font-normal"> · {count}</span>}</h2>
    <div className="mt-3">{children}</div>
  </section>
);
const Empty = ({ children }) => <p className="text-xs text-slate-400">{children}</p>;

export default function CaseShared() {
  const { token } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const base = `${BACKEND_URL}/api/public/case-share/${token}`;

  useEffect(() => {
    api.get(`/public/case-share/${token}`).then((r) => setData(r.data)).catch((err) => setError(formatApiErrorDetail(err.response?.data?.detail)));
  }, [token]);

  if (error)
    return (
      <div className="themeable min-h-screen bg-[#F8FAFC] flex flex-col items-center justify-center text-center px-6" data-testid="shared-error">
        <Lock className="text-slate-300" size={40} strokeWidth={1.2} />
        <p className="text-sm text-slate-600 mt-4 max-w-sm">{error}</p>
      </div>
    );
  if (!data)
    return <div className="themeable min-h-screen bg-[#F8FAFC] flex items-center justify-center"><Loader2 className="animate-spin text-[#0284C7]" size={24} /></div>;

  const symbol = data.ledger.currency === "USD" ? "US$" : "S/";
  const route = data.route?.stages.length ? data.route : null;
  return (
    <div className="themeable min-h-screen bg-[#F8FAFC] [overflow-wrap:anywhere]" data-testid="shared-case-page">
      <header className="bg-[#0F172A] text-white px-5 sm:px-10 py-8">
        <p className="text-[11px] tracking-[0.2em] uppercase text-sky-300 font-semibold">OnBuySolutions · Expediente compartido · solo lectura</p>
        <h1 className="font-heading font-bold text-2xl sm:text-3xl mt-2" data-testid="shared-title">{data.title}</h1>
        {data.description && <p className="text-sm text-slate-300 mt-2 max-w-3xl">{data.description}</p>}
        <p className="text-[11px] text-slate-400 mt-3">Compartido por el cliente. Enlace válido hasta el {fmt(data.expires_at)}.</p>
      </header>
      <main className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-5">
        {route && (
          <Section id="route" title={`Ruta del caso · ${route.label}`}>
            <ol className="space-y-2">
              {route.stages.map((s, i) => (
                <li key={s.key} className="flex items-start gap-3 text-xs">
                  <span className={`shrink-0 w-5 h-5 rounded-full text-[10px] font-bold flex items-center justify-center ${i < route.current ? "bg-emerald-500 text-white" : i === route.current ? "bg-[#0284C7] text-white" : "bg-slate-200 text-slate-500"}`}>{i < route.current ? <Check size={11} /> : i + 1}</span>
                  <span className="min-w-0"><b className={i === route.current ? "text-[#0284C7]" : "text-[#0F172A]"}>{s.title}{i === route.current ? " (etapa actual)" : ""}</b><span className="block text-slate-500">{s.desc}</span></span>
                </li>
              ))}
            </ol>
          </Section>
        )}
        {data.summary && (
          <Section id="summary" title="Resumen del caso">
            <p className="text-[11px] text-slate-400 mb-2">Ficha elaborada por IA a partir de lo aportado por el cliente. Contrástala con los documentos.</p>
            <pre className="text-xs text-slate-700 whitespace-pre-wrap font-sans leading-relaxed">{data.summary}</pre>
          </Section>
        )}
        <Section id="facts" title="Cronología de hechos" count={data.facts.length}>
          {!data.facts.length ? <Empty>Sin hechos registrados.</Empty> : (
            <ol className="space-y-2.5">
              {data.facts.map((f, i) => (
                <li key={i} className="text-xs text-slate-700 leading-relaxed"><b className="text-[#0F172A]">{fmt(f.date)}</b> · {f.text}{f.file && <span className="block text-[11px] text-slate-400">Prueba: {f.file}</span>}</li>
              ))}
            </ol>
          )}
        </Section>
        <Section id="events" title="Plazos y etapas" count={data.events.length}>
          {!data.events.length ? <Empty>Sin plazos registrados.</Empty> : (
            <ul className="space-y-2">
              {data.events.map((e, i) => (
                <li key={i} className={`text-xs flex items-start gap-2 ${e.done ? "text-slate-400 line-through" : "text-slate-700"}`}>
                  <CalendarClock size={13} className="text-[#0284C7] shrink-0 mt-0.5" /><span className="min-w-0"><b>{fmt(e.date)}</b> · {e.title}{e.note && <span className="block text-[11px] text-slate-400 no-underline">{e.note}</span>}</span>
                </li>
              ))}
            </ul>
          )}
        </Section>
        <Section id="ledger" title="Pagos y deudas" count={data.ledger.entries.length}>
          {!data.ledger.entries.length ? <Empty>Sin movimientos registrados.</Empty> : (
            <>
              <p className="text-xs text-slate-700 mb-3" data-testid="shared-ledger-balance">Cargos {symbol} {money(data.ledger.charges)} · Pagos {symbol} {money(data.ledger.paid)} · <b>Saldo {symbol} {money(data.ledger.balance)}</b></p>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <tbody>
                    {data.ledger.entries.map((e, i) => (
                      <tr key={i} className="border-t border-slate-100"><td className="py-1.5 pr-3 whitespace-nowrap">{fmt(e.date)}</td><td className="pr-3">{e.type === "cargo" ? "Cargo" : "Pago"}</td><td className="pr-3 min-w-[9rem]">{e.concept}</td><td className="text-right whitespace-nowrap">{symbol} {money(e.amount)}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </Section>
        <Section id="documents" title="Documentos redactados" count={data.documents.length}>
          {!data.documents.length ? <Empty>Sin documentos redactados.</Empty> : (
            <ul className="divide-y divide-slate-100">
              {data.documents.map((d) => (
                <li key={`${d.message_id}-${d.doc_index}`} className="py-2 flex items-center justify-between gap-3 text-xs">
                  <span className="flex items-center gap-2 min-w-0"><FileText size={14} className="text-[#0284C7] shrink-0" /><span className="font-semibold text-[#0F172A] min-w-0">{d.title}</span></span>
                  <span className="shrink-0 flex gap-3">
                    <a className={link} href={`${base}/documents/${d.message_id}/${d.doc_index}`} data-testid={`shared-doc-pdf-${d.message_id}-${d.doc_index}`}><Download size={11} /> PDF</a>
                    <a className={link} href={`${base}/documents/${d.message_id}/${d.doc_index}?format=docx`} data-testid={`shared-doc-word-${d.message_id}-${d.doc_index}`}><Download size={11} /> Word</a>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Section>
        <Section id="files" title="Archivos y pruebas" count={data.files.length}>
          {!data.files.length ? <Empty>Sin archivos.</Empty> : (
            <ul className="divide-y divide-slate-100">
              {data.files.map((f) => (
                <li key={f.stored_name} className="py-2 flex items-start justify-between gap-3 text-xs">
                  <span className="min-w-0"><span className="block font-semibold text-[#0F172A] break-all">{f.filename}</span>{f.resumen && <span className="block text-[11px] text-slate-500">{f.tipo ? `${f.tipo}. ` : ""}{f.resumen}</span>}</span>
                  <a className={`${link} shrink-0`} href={`${base}/files/${f.stored_name}`} target="_blank" rel="noreferrer" data-testid={`shared-file-${f.stored_name}`}><Download size={11} /> Abrir</a>
                </li>
              ))}
            </ul>
          )}
        </Section>
        <p className="text-[11px] text-slate-400 leading-relaxed">
          Expediente organizado con asistencia de inteligencia artificial en onbuysolutions.com. La información fue aportada por el cliente y no ha sido verificada por un abogado.
        </p>
      </main>
    </div>
  );
}
