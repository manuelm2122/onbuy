import { useEffect, useRef, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { useCases } from "@/hooks/useCases";
import { useCaseChat } from "@/hooks/useCaseChat";
import { useCaseReport } from "@/hooks/useCaseReport";
import { useCaseProposals } from "@/hooks/useCaseProposals";
import { ProposalsBar } from "@/components/consulting/ProposalCards";
import { CaseSummary } from "@/components/consulting/CaseSummary";
import { CaseRoute } from "@/components/consulting/CaseRoute";
import { CaseDetails } from "@/components/consulting/CaseDetails";
import { PaymentDialog } from "@/components/PaymentDialog";
import { CaseCreditsBar } from "@/components/CaseCreditsBar";
import { CaseList } from "@/components/consulting/CaseList";
import { CaseEmptyState } from "@/components/consulting/CaseEmptyState";
import { CaseHeader } from "@/components/consulting/CaseHeader";
import { CaseMessages } from "@/components/consulting/CaseMessages";
import { CaseComposer } from "@/components/consulting/CaseComposer";
import { CaseFormDialog } from "@/components/consulting/CaseFormDialog";
import { CaseLibraryDialog } from "@/components/consulting/CaseLibraryDialog";
import { CaseImageDialog } from "@/components/consulting/CaseImageDialog";
import { PromoBanner } from "@/components/PromoBanner";
import { ClientPicker } from "@/components/consulting/ClientPicker";

export const AdminConsulting = ({ openCaseId }) => {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";
  const [client, setClient] = useState(null);
  const store = useCases(openCaseId, client?.id);
  const { selected } = store;
  const chat = useCaseChat(store);
  const report = useCaseReport({ ...store, isAdmin });
  const proposals = useCaseProposals(selected?.id, `${store.messages.length}-${chat.sending}`, store.refresh);
  const [dialog, setDialog] = useState(null);
  const [tool, setTool] = useState(null);
  const [full, setFull] = useState(false);
  const { reload } = proposals;
  useEffect(() => {
    if (!tool) reload();
  }, [tool, reload]);
  const cards = { ...proposals, openTool: setTool, symbol: proposals.summary?.currency === "USD" ? "US$" : "S/" };
  const close = (open) => !open && setDialog(null);
  const clientCase = !isAdmin && !!selected && !selected.is_admin_case;
  const locked = clientCase && (selected.credits_left ?? 0) <= 0;
  const mustPay = clientCase && (locked || selected.payment_status !== "autorizada");
  const s = proposals.summary;
  const hasDetails = !!selected && (!!selected.route || (clientCase && !mustPay) || !!(s && (s.next_event || s.ledger.count || s.checklist.total || s.facts)));
  const creditsBar = clientCase && <CaseCreditsBar selected={selected} onPay={() => setDialog("pay")} />;
  const panelRef = useRef(null);
  const selectedId = selected?.id;
  const fullRef = useRef(false);
  const openFull = () => {
    if (window.innerWidth >= 1024 || fullRef.current) return;
    fullRef.current = true;
    window.history.pushState({ caseChat: true }, "");
    setFull(true);
  };
  useEffect(() => {
    if (!selectedId) return;
    if (window.innerWidth >= 1024) panelRef.current?.scrollIntoView({ block: "start", behavior: "smooth" });
    else openFull();
  }, [selectedId]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const onPop = () => {
      fullRef.current = false;
      setFull(false);
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);
  useEffect(() => {
    if (!full) return undefined;
    document.body.classList.add("max-lg:overflow-hidden");
    return () => document.body.classList.remove("max-lg:overflow-hidden");
  }, [full]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[320px_minmax(0,1fr)] gap-4 sm:gap-6 -mx-3 sm:mx-0" data-testid="consulting-panel">
      {!isAdmin && <PromoBanner cta={false} className="lg:col-span-2" />}
      {isAdmin && <ClientPicker client={client} onSelect={setClient} />}
      <CaseList
        client={client}
        cases={store.cases}
        selectedId={selected?.id}
        isAdmin={isAdmin}
        onOpen={(id) => { store.openCase(id); openFull(); }}
        onDelete={store.deleteCase}
        onNew={client ? null : () => setDialog("new")}
      />

      {!selected ? (
        <CaseEmptyState isAdmin={isAdmin} />
      ) : (
        <div ref={panelRef} data-testid="case-chat-panel" className={`bg-[#F8FAFC] border border-slate-200 flex flex-col min-w-0 [overflow-wrap:anywhere] scroll-mt-2 lg:static lg:h-[calc(100dvh-3rem)] lg:min-h-[600px] ${full ? "fixed inset-0 z-40 h-[100dvh] lg:z-auto" : "hidden lg:flex"}`}>
          <CaseHeader
            selected={selected}
            report={report}
            onEdit={() => setDialog("edit")}
            onLibrary={() => setDialog("library")}
            onImage={() => setDialog("image")}
            onChanged={store.refresh}
            onOrganize={proposals.organize}
            tool={tool}
            setTool={setTool}
            onBack={() => window.history.back()}
          />
          {hasDetails && (
            <CaseDetails selected={selected} summary={s} credits={clientCase && !mustPay ? selected.credits_left ?? 0 : null}>
              <CaseRoute selected={selected} onChanged={store.refresh} />
              <CaseSummary summary={s} symbol={cards.symbol} onOpen={setTool} />
              {!mustPay && creditsBar}
            </CaseDetails>
          )}
          {mustPay && creditsBar}
          <CaseMessages store={store} chat={chat} proposals={cards} isAdmin={isAdmin} />
          <ProposalsBar proposals={proposals} />
          <CaseComposer key={selected.id} chat={chat} locked={locked} caseId={selected.id} onChanged={store.refresh} />
        </div>
      )}

      <CaseFormDialog open={dialog === "new"} onOpenChange={close} onSubmit={store.createCase} />
      {selected && (
        <>
          <CaseFormDialog open={dialog === "edit"} onOpenChange={close} editing={selected} onSubmit={store.updateCase} />
          <CaseLibraryDialog open={dialog === "library"} onOpenChange={close} caseId={selected.id} onChanged={store.refresh} onUpload={() => { setDialog(null); setTool("uploads"); }} />
          <CaseImageDialog open={dialog === "image"} onOpenChange={close} caseId={selected.id} isAdmin={isAdmin} credits={proposals.image_credits} onDone={store.refresh} />
        </>
      )}
      {selected && !isAdmin && (
        <PaymentDialog itemType="case" item={selected} open={dialog === "pay"} onOpenChange={close} onPaid={store.refresh} />
      )}
    </div>
  );
};
