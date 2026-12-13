import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";

const EMPTY = { working: false, items: [], summary: null, image_credits: null };
const renamed = (items) => items.filter((p) => ["renombrar", "imagen"].includes(p.kind) && p.status === "aplicada").length;

export const useCaseProposals = (caseId, activity, onRefresh) => {
  const [state, setState] = useState(EMPTY);
  const watchRef = useRef(0);
  const renamedRef = useRef(null);
  const refreshRef = useRef(onRefresh);
  refreshRef.current = onRefresh;

  const accept = useCallback((data, refresh = false) => {
    const count = renamed(data.items);
    if (refresh || (renamedRef.current !== null && count !== renamedRef.current)) refreshRef.current();
    renamedRef.current = count;
    setState(data);
  }, []);

  const load = useCallback(() => {
    if (caseId) api.get(`/cases/${caseId}/proposals`).then(({ data }) => accept(data)).catch(() => {});
  }, [caseId, accept]);

  useEffect(() => {
    renamedRef.current = null;
    setState(EMPTY);
    load();
  }, [load]);

  useEffect(() => {
    watchRef.current = Date.now() + 45000;
  }, [caseId, activity]);

  useEffect(() => {
    const generating = state.items.some((p) => p.status === "aplicando");
    const timer = setInterval(() => (state.working || generating || Date.now() < watchRef.current) && load(), 4000);
    return () => clearInterval(timer);
  }, [state.working, state.items, load]);

  const call = async (method, path, body, refresh, ok) => {
    try {
      const { data } = await api[method](`/cases/${caseId}/proposals${path}`, body);
      accept(data, refresh);
      if (ok) toast.success(ok);
      return true;
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail) || "No se pudo completar la acción");
      return false;
    }
  };
  const heavy = (p) => ["calculo", "renombrar", "ruta", "tipo", "imagen"].includes(p.kind);

  return {
    ...state,
    reload: load,
    pending: state.items.filter((p) => p.status === "pendiente" && !["aviso", "imagen"].includes(p.kind)).length,
    approve: (p) => call("post", `/${p.id}/apply`, undefined, heavy(p), p.kind === "imagen" ? "Imagen generada y añadida al chat" : "Registrado en el expediente"),
    dismiss: (p) => call("post", `/${p.id}/dismiss`),
    undo: (p) => call("post", `/${p.id}/undo`, undefined, heavy(p), "Cambio deshecho"),
    edit: (p, data) => call("put", `/${p.id}`, { data }),
    approveAll: () => call("post", "/apply-all", undefined, true, "Sugerencias registradas en el expediente"),
    organize: () => call("post", "/organize", undefined, false, "El agente está revisando todo el expediente. Las sugerencias aparecerán al final del chat."),
  };
};
