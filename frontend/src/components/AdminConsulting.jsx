import { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { useCases } from "@/hooks/useCases";
import { useCaseChat } from "@/hooks/useCaseChat";
import { useCaseReport } from "@/hooks/useCaseReport";
import { useCaseProposals } from "@/hooks/useCaseProposals";
import { ProposalsBar } from "@/components/consulting/ProposalCards";
import { CaseSummary } from "@/components/consulting/CaseSummary";
import { CaseRoute } from "@/components/consulting/CaseRoute";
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

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[320px_minmax(0,1fr)] gap-6" data-testid="consulting-panel">
      {!isAdmin && <PromoBanner cta={false} className="lg:col-span-2" />}
      {isAdmin && <ClientPicker client={client} onSelect={setClient} />}
      <CaseList
        client={client}
        cases={store.cases}
        selectedId={selected?.id}
        isAdmin={isAdmin}
        onOpen={store.openCase}
        onDelete={store.deleteCase}
        onNew={client ? null : () => setDialog("new")}
      />

      {!selected ? (
        <CaseEmptyState isAdmin={isAdmin} />
      ) : (
        <div data-testid="case-chat-panel" className={`bg-[#F8FAFC] border border-slate-200 flex flex-col min-w-0 lg:static lg:h-[72vh] lg:min-h-[600px] ${full ? "fixed inset-0 z-40 h-[100dvh]" : "h-[88dvh] min-h-[600px]"}`}>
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
            full={full}
            onFull={() => setFull(!full)}
          />
          <CaseRoute selected={selected} onChanged={store.refresh} />
          <CaseSummary summary={proposals.summary} symbol={cards.symbol} onOpen={setTool} />
          {clientCase && <CaseCreditsBar selected={selected} onPay={() => setDialog("pay")} />}
          <CaseMessages store={store} chat={chat} proposals={cards} isAdmin={isAdmin} />
          <ProposalsBar proposals={proposals} />
          <CaseComposer key={selected.id} chat={chat} locked={locked} caseId={selected.id} onChanged={store.refresh} />
        </div>
      )}

      <CaseFormDialog open={dialog === "new"} onOpenChange={close} onSubmit={store.createCase} />
      {selected && (
        <>
          <CaseFormDialog open={dialog === "edit"} onOpenChange={close} editing={selected} onSubmit={store.updateCase} />
          <CaseLibraryDialog open={dialog === "library"} onOpenChange={close} caseId={selected.id} />
          <CaseImageDialog open={dialog === "image"} onOpenChange={close} caseId={selected.id} isAdmin={isAdmin} onDone={store.refresh} />
        </>
      )}
      {selected && !isAdmin && (
        <PaymentDialog itemType="case" item={selected} open={dialog === "pay"} onOpenChange={close} onPaid={store.refresh} />
      )}
    </div>
  );
};
