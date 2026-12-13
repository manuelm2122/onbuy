import { useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";

let openConfirm = null;

export const confirmDialog = (options) =>
  openConfirm ? new Promise((resolve) => openConfirm({ ...options, resolve })) : Promise.resolve(window.confirm(options.description || options.title));

export const ConfirmHost = () => {
  const [state, setState] = useState(null);
  useEffect(() => {
    openConfirm = setState;
    return () => { openConfirm = null; };
  }, []);
  const close = (answer) => {
    state?.resolve(answer);
    setState(null);
  };
  const danger = state?.danger !== false;
  return (
    <Dialog open={!!state} onOpenChange={(o) => !o && close(false)}>
      <DialogContent className="sm:max-w-md" data-testid="confirm-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-lg flex items-center gap-2.5">
            {danger && <AlertTriangle size={19} className="text-red-600 shrink-0" />} {state?.title}
          </DialogTitle>
          <DialogDescription className="leading-relaxed pt-1" data-testid="confirm-description">{state?.description}</DialogDescription>
        </DialogHeader>
        <DialogFooter className="gap-2 sm:gap-2 mt-2">
          <button type="button" onClick={() => close(false)} data-testid="confirm-cancel-btn" className="border border-slate-300 hover:border-slate-500 text-slate-600 font-semibold px-5 py-2.5 rounded-full text-sm transition-colors">
            Cancelar
          </button>
          <button type="button" onClick={() => close(true)} data-testid="confirm-accept-btn" className={`${danger ? "bg-red-600 hover:bg-red-500" : "bg-[#0284C7] hover:bg-[#0EA5E9]"} text-white font-semibold px-5 py-2.5 rounded-full text-sm transition-colors`}>
            {state?.confirmLabel || "Confirmar"}
          </button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
