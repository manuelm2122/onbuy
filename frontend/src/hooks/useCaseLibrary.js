import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { downloadFromApi } from "@/lib/download";
import { confirmDialog } from "@/components/panel/confirm";

const fail = (err) => toast.error(err.response ? formatApiErrorDetail(err.response.data?.detail) : err.message);

export const useCaseLibrary = (caseId, open, onChanged) => {
  const [trash, setTrash] = useState(false);
  const [data, setData] = useState(null);
  const [selected, setSelected] = useState(() => new Set());
  const [busy, setBusy] = useState(null);
  const [proposals, setProposals] = useState(null);
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState("all");
  const [preview, setPreview] = useState(null);

  const load = useCallback(async (inTrash) => {
    try {
      const res = await api.get(`/cases/${caseId}/library`, { params: { trash: inTrash } });
      setData(res.data);
    } catch {
      toast.error("No se pudo cargar la biblioteca de documentos");
      setData({ items: [], trash_count: 0, trash_days: 30 });
    }
  }, [caseId]);

  useEffect(() => {
    if (!open) return;
    setData(null);
    setSelected(new Set());
    setProposals(null);
    load(trash);
  }, [open, trash, load]);

  useEffect(() => {
    if (!open) { setTrash(false); setQuery(""); setKind("all"); }
  }, [open]);

  const items = useMemo(() => data?.items || [], [data]);
  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items.filter((i) => (kind === "all" || i.type === kind) && (!q || i.name.toLowerCase().includes(q)));
  }, [items, query, kind]);
  const chosen = visible.filter((i) => selected.has(i.key));

  const toggle = (key) => setSelected((prev) => {
    const next = new Set(prev);
    if (next.has(key)) next.delete(key); else next.add(key);
    return next;
  });
  const toggleAll = () => setSelected(chosen.length === visible.length ? new Set() : new Set(visible.map((i) => i.key)));

  const act = async (action, keys, confirm) => {
    if (!keys.length || (confirm && !(await confirmDialog(confirm)))) return;
    setBusy(action);
    try {
      const res = await api.post(`/cases/${caseId}/library/${action}`, { keys });
      toast.success(res.data.message);
      setSelected(new Set());
      await load(trash);
      onChanged?.();
    } catch (err) {
      fail(err);
    } finally {
      setBusy(null);
    }
  };

  const remove = (keys) => act("trash", keys);
  const restore = (keys) => act("restore", keys);
  const purge = (keys) => act("purge", keys, {
    title: keys.length === 1 ? "¿Borrar definitivamente?" : `¿Borrar definitivamente ${keys.length} documentos?`,
    description: "Los archivos subidos se eliminan del expediente y no se pueden recuperar. Los documentos redactados salen de la biblioteca; su texto sigue en la conversación.",
    confirmLabel: "Borrar definitivamente",
  });

  const rename = async (item, name) => {
    try {
      await api.put(`/cases/${caseId}/library/name`, { key: item.key, name });
      toast.success("Nombre actualizado");
      await load(trash);
      onChanged?.();
      return true;
    } catch (err) {
      fail(err);
      return false;
    }
  };

  const suggest = async () => {
    setBusy("suggest");
    try {
      const res = await api.post(`/cases/${caseId}/library/suggest-names`, { keys: (chosen.length ? chosen : visible).map((i) => i.key) });
      if (res.data.suggestions.length) setProposals(res.data.suggestions);
      else toast.info("La IA revisó los documentos: sus nombres ya son claros.");
    } catch (err) {
      fail(err);
    } finally {
      setBusy(null);
    }
  };

  const applyNames = async (rows) => {
    setBusy("apply");
    try {
      const res = await api.post(`/cases/${caseId}/library/apply-names`, { items: rows.map((r) => ({ key: r.key, name: r.new })) });
      toast.success(res.data.message);
      setProposals(null);
      setSelected(new Set());
      await load(trash);
      onChanged?.();
    } catch (err) {
      fail(err);
    } finally {
      setBusy(null);
    }
  };

  const zip = async (keys) => {
    setBusy("zip");
    try {
      await downloadFromApi(`/cases/${caseId}/library/zip`, { method: "POST", body: { keys }, fallback: "Documentos.zip" });
      toast.success(`${keys.length} documento${keys.length === 1 ? "" : "s"} en un solo ZIP`);
    } catch (err) {
      fail(err);
    } finally {
      setBusy(null);
    }
  };

  const download = async (item, format = "pdf") => {
    setBusy(`dl-${item.key}`);
    try {
      if (item.type === "file") await downloadFromApi(`/cases/${caseId}/files/${item.stored_name}`, { fallback: item.name });
      else await downloadFromApi(`/cases/${caseId}/export-pdf`, {
        method: "POST",
        body: { message_id: item.message_id, only_document: true, doc_index: item.doc_index, format },
        fallback: `${item.name.replace(/[^\w-]/g, "_").slice(0, 40)}.${format}`,
      });
    } catch (err) {
      fail(err);
    } finally {
      setBusy(null);
    }
  };

  return {
    trash, setTrash, data, items, visible, chosen, selected, toggle, toggleAll, busy, query, setQuery, kind, setKind,
    remove, restore, purge, rename, suggest, proposals, setProposals, applyNames, download, zip, preview, setPreview, caseId,
  };
};
