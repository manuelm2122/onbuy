import { Check, Download, FileCheck2 } from "lucide-react";
import { BACKEND_URL } from "@/lib/api";
import { PortalQuote } from "@/components/audits/portal/PortalQuote";
import { PortalPayment } from "@/components/audits/portal/PortalPayment";
import { PortalDocuments } from "@/components/audits/portal/PortalDocuments";

const STEPS = ["Tus datos", "Cotización", "Pago", "Documentos", "Informe"];

const currentStep = (p) => {
  if (p.reports.length) return 4;
  if (!p.quote || p.quote.status !== "aceptada") return 1;
  if (p.payment.status !== "aprobado") return 2;
  return 3;
};

export const AuditPortal = ({ token, portal, onPortal }) => {
  const step = currentStep(portal);
  const accepted = portal.quote?.status === "aceptada";
  return (
    <div className="space-y-6" data-testid="audit-portal">
      <section>
        <p className="text-[11px] tracking-[0.2em] uppercase text-[#0284C7] font-semibold">Tu auditoría{portal.company_name ? ` · ${portal.company_name}` : ""}</p>
        <h1 className="font-heading font-black text-3xl sm:text-4xl text-[#0F172A] mt-2" data-testid="portal-greeting">Hola, {portal.client_name.split(" ")[0]}.</h1>
        <p className="text-sm text-slate-600 mt-2">Desde este enlace sigues cada paso de tu auditoría. Guárdalo: no necesitas crear una cuenta.</p>
        <ol className="mt-6 grid grid-cols-5 gap-1.5 sm:gap-2" data-testid="portal-steps">
          {STEPS.map((text, i) => (
            <li key={text} data-testid={`portal-step-${i}`} data-state={i < step ? "done" : i === step ? "current" : "todo"}
              className={`border-t-2 pt-2 ${i <= step ? "border-[#0284C7]" : "border-slate-200"}`}>
              <span className={`flex items-center gap-1 text-[11px] sm:text-xs font-semibold ${i <= step ? "text-[#0F172A]" : "text-slate-400"}`}>
                {i < step && <Check size={13} className="text-emerald-600 shrink-0" />}<span className="truncate">{text}</span>
              </span>
            </li>
          ))}
        </ol>
      </section>

      {portal.reports.length > 0 && (
        <div className="bg-white border-2 border-emerald-300 p-4 sm:p-8" data-testid="portal-report">
          <h2 className="font-heading font-bold text-lg text-[#0F172A] flex items-center gap-2"><FileCheck2 size={20} className="text-emerald-600" /> Tu informe de auditoría está listo</h2>
          <p className="text-sm text-slate-600 mt-2">Descárgalo cuando quieras desde este enlace.</p>
          <ul className="mt-4 space-y-2">
            {portal.reports.map((r) => (
              <li key={r.id}>
                <a href={`${BACKEND_URL}/api/public/audit-intake/${token}/reports/${r.id}`} data-testid={`portal-report-link-${r.id}`} className="inline-flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500 text-white font-semibold px-6 py-3 rounded-full text-sm transition-colors max-w-full">
                  <Download size={16} className="shrink-0" /> <span className="truncate">{r.filename}</span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
      {!portal.quote && (
        <div className="bg-white border border-slate-200 p-6 sm:p-8" data-testid="portal-waiting-quote">
          <h2 className="font-heading font-bold text-lg text-[#0F172A]">Estamos preparando tu cotización</h2>
          <p className="text-sm text-slate-600 mt-2 leading-relaxed">Ya recibimos tus datos. Cuando la cotización esté lista te avisaremos por WhatsApp o correo y la verás aquí mismo.</p>
        </div>
      )}
      {portal.quote && <PortalQuote token={token} portal={portal} onPortal={onPortal} />}
      {accepted && <PortalPayment token={token} portal={portal} onPortal={onPortal} />}
      {accepted && portal.documents.enabled && <PortalDocuments token={token} documents={portal.documents} onPortal={onPortal} />}
    </div>
  );
};
