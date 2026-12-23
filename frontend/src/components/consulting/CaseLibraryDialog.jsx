import { FolderOpen, Loader2, Trash2 } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { useCaseLibrary } from "@/hooks/useCaseLibrary";
import { LibraryToolbar } from "@/components/library/LibraryToolbar";
import { LibraryRow } from "@/components/library/LibraryRow";
import { LibraryPreview } from "@/components/library/LibraryPreview";
import { RenameProposals } from "@/components/library/RenameProposals";

const Empty = ({ lib }) => {
  const Icon = lib.trash ? Trash2 : FolderOpen;
  const text = lib.items.length
    ? "Ningún documento coincide con la búsqueda o el filtro."
    : lib.trash
      ? "La papelera está vacía."
      : "Aún no hay documentos en este caso. Pídele al agente que redacte una carta, denuncia o contrato, o sube tus archivos con «Subir archivos».";
  return (
    <div className="py-12 text-center" data-testid="library-empty">
      <Icon className="mx-auto text-slate-300" size={34} strokeWidth={1.2} />
      <p className="text-xs text-slate-500 mt-3 max-w-xs mx-auto leading-relaxed">{text}</p>
    </div>
  );
};

export const CaseLibraryDialog = ({ open, onOpenChange, caseId, onUpload, onChanged }) => {
  const lib = useCaseLibrary(caseId, open, onChanged);
  const days = lib.data?.trash_days ?? 30;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-3xl h-[92dvh] sm:h-[86dvh] flex flex-col gap-3 overflow-hidden" data-testid="library-dialog">
        <DialogHeader className="pr-6 text-left">
          <DialogTitle className="font-heading text-xl" data-testid="library-title">{lib.proposals ? "Nombres propuestos por la IA" : lib.trash ? "Papelera" : "Biblioteca de documentos"}</DialogTitle>
          <DialogDescription>
            {lib.trash
              ? `Lo que eliminas se guarda aquí ${days} días y luego se borra solo. Mientras tanto el agente no lo usa y sigue ocupando espacio.`
              : "Todo lo que redactó el agente y lo que subiste a este caso, en un solo lugar."}
          </DialogDescription>
        </DialogHeader>
        {lib.proposals ? (
          <div className="flex-1 min-h-0 overflow-y-auto -mx-1 px-1"><RenameProposals lib={lib} /></div>
        ) : (
          <>
            <LibraryToolbar lib={lib} onUpload={onUpload} />
            <div className="flex-1 min-h-0 overflow-y-auto -mx-1 px-1" data-testid="library-list">
              {!lib.data ? (
                <div className="py-12 flex justify-center"><Loader2 className="animate-spin text-[#0284C7]" size={22} /></div>
              ) : lib.visible.length === 0 ? <Empty lib={lib} /> : (
                <ul className="space-y-2 pb-1">{lib.visible.map((item) => <LibraryRow key={item.key} item={item} lib={lib} />)}</ul>
              )}
            </div>
          </>
        )}
        <LibraryPreview lib={lib} />
      </DialogContent>
    </Dialog>
  );
};
