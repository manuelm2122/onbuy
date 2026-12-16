import { FaqSection } from "@/components/FaqSection";
import { SiteFooter } from "@/components/SiteFooter";
import { WhatsAppButton } from "@/components/WhatsAppButton";
import { ContactSection } from "@/components/ContactSection";
import { AuditNav } from "@/components/audit/AuditNav";
import { AuditHero } from "@/components/audit/AuditHero";
import { AuditFeatures, AuditLegal, AuditQuote, AuditSteps } from "@/components/audit/AuditSections";

export default function Landing() {
  return (
    <div className="bg-[#020617] text-slate-100 min-h-screen overflow-x-clip" data-testid="audit-landing-page">
      <AuditNav />
      <main>
        <AuditHero />
        <AuditSteps />
        <AuditFeatures />
        <AuditLegal />
        <AuditQuote />
        <FaqSection />
        <ContactSection defaultService="auditorias" heading="Hablemos de tu condominio" />
      </main>
      <SiteFooter />
      <WhatsAppButton defaultService="auditorias" />
    </div>
  );
}
