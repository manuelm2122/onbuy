import { useEffect, useState, useCallback, useRef } from "react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";

const apiError = (err) => toast.error(formatApiErrorDetail(err.response?.data?.detail));

export const useCases = (openCaseId, ownerId = null) => {
  const [cases, setCases] = useState(null);
  const [selected, setSelected] = useState(null);
  const [messages, setMessages] = useState([]);
  const [hasMore, setHasMore] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const keepScrollRef = useRef(false);

  const loadCases = useCallback(async () => {
    try {
      const { data } = await api.get("/cases", { params: ownerId ? { owner_id: ownerId } : {} });
      setCases(data);
    } catch {
      toast.error("No se pudieron cargar los casos");
    }
  }, [ownerId]);

  const openCase = useCallback(async (id) => {
    try {
      const { data } = await api.get(`/cases/${id}`);
      setSelected(data.case);
      setMessages(data.messages);
      setHasMore(data.has_more);
    } catch {
      toast.error("No se pudo abrir el caso");
    }
  }, []);

  useEffect(() => {
    setCases(null);
    setSelected(null);
    setMessages([]);
    loadCases();
  }, [loadCases]);

  useEffect(() => {
    if (openCaseId) openCase(openCaseId);
  }, [openCaseId, openCase]);

  const refresh = useCallback(() => {
    if (selected) openCase(selected.id);
    loadCases();
  }, [selected, openCase, loadCases]);

  const loadOlder = async () => {
    const first = messages.find((m) => m.created_at);
    if (!first || loadingOlder) return;
    setLoadingOlder(true);
    try {
      const { data } = await api.get(`/cases/${selected.id}`, { params: { before: first.created_at } });
      keepScrollRef.current = true;
      setMessages((prev) => [...data.messages, ...prev]);
      setHasMore(data.has_more);
    } catch {
      toast.error("No se pudieron cargar los mensajes anteriores");
    } finally {
      setLoadingOlder(false);
    }
  };

  const createCase = async (form) => {
    try {
      const { data } = await api.post("/cases", form);
      toast.success("Caso creado");
      await loadCases();
      openCase(data.id);
      return true;
    } catch (err) {
      apiError(err);
      return false;
    }
  };

  const updateCase = async (form) => {
    try {
      const { data } = await api.put(`/cases/${selected.id}`, form);
      setSelected(data);
      toast.success("Caso actualizado");
      loadCases();
      return true;
    } catch (err) {
      apiError(err);
      return false;
    }
  };

  const deleteCase = async (c) => {
    if (!window.confirm(`¿Eliminar el caso "${c.title}" con todo su historial y archivos? Esta acción es irreversible.`)) return;
    try {
      const { data } = await api.delete(`/cases/${c.id}`);
      toast.success(data.message);
      if (selected?.id === c.id) {
        setSelected(null);
        setMessages([]);
      }
      loadCases();
    } catch (err) {
      apiError(err);
    }
  };

  return {
    cases, selected, setSelected, messages, setMessages, hasMore, loadingOlder, keepScrollRef,
    loadCases, openCase, refresh, loadOlder, createCase, updateCase, deleteCase,
  };
};
