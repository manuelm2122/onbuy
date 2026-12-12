import { useState, useRef } from "react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { postCaseChat, newClientMsgId, sleep } from "@/lib/caseChat";

export const useCaseChat = ({ selected, setSelected, setMessages, openCase, loadCases }) => {
  const [input, setInput] = useState("");
  const [pendingFiles, setPendingFiles] = useState([]);
  const [sending, setSending] = useState(false);
  const [writing, setWriting] = useState(false);
  const outboxRef = useRef({});

  const patchMessage = (id, patch) =>
    setMessages((prev) => prev.map((m) => (m.id === id ? { ...m, ...patch } : m)));

  const refreshAfterChat = async (id) => {
    for (let attempt = 0; attempt < 3; attempt++) {
      try {
        const { data } = await api.get(`/cases/${id}`);
        setSelected(data.case);
        const last = data.messages[data.messages.length - 1];
        if (last && last.role === "assistant") {
          const oldest = data.messages[0].created_at;
          setMessages((prev) => [...prev.filter((m) => m.created_at && m.created_at < oldest), ...data.messages]);
          break;
        }
      } catch {
        // reintenta
      }
      await sleep(700 * (attempt + 1));
    }
    loadCases();
  };

  const deliver = async (id, maxAttempts) => {
    const job = outboxRef.current[id];
    setSending(true);
    let lastErr = null;
    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      patchMessage(id, { delivery: attempt === 1 ? null : { state: "retrying", attempt: attempt - 1, max: maxAttempts - 1 } });
      setWriting(false);
      try {
        const answer = await postCaseChat({ ...job, onChunk: (partial) => setWriting(!!partial.trim()) });
        delete outboxRef.current[id];
        patchMessage(id, { delivery: null });
        setMessages((prev) => [...prev, { id: `local-assistant-${Date.now()}`, role: "assistant", content: answer, attachments: [] }]);
        await refreshAfterChat(job.caseId);
        setSending(false);
        return;
      } catch (err) {
        lastErr = err;
        if (!err.auto) break;
        if (attempt < maxAttempts) await sleep(1500 * attempt);
      }
    }
    patchMessage(id, {
      delivery: { state: "failed", error: lastErr.message, canRetry: !!lastErr.retryable, canReport: !!job.manualTried },
    });
    if (lastErr.status === 402) openCase(job.caseId);
    setSending(false);
  };

  const sendMessage = async (quick) => {
    const direct = typeof quick === "string" ? quick : null;
    if ((!direct && !input.trim() && pendingFiles.length === 0) || sending) return;
    const text = direct || input.trim();
    const id = `local-${Date.now()}`;
    outboxRef.current[id] = { caseId: selected.id, text, files: direct ? [] : pendingFiles, clientMsgId: newClientMsgId(), manualTried: false };
    if (!direct) {
      setInput("");
      setPendingFiles([]);
    }
    setMessages((prev) => [...prev, { id, role: "user", content: text || "(archivos adjuntos)", attachments: [] }]);
    await deliver(id, 4);
  };

  const retryMessage = (m) => {
    if (sending || !outboxRef.current[m.id]) return;
    outboxRef.current[m.id].manualTried = true;
    deliver(m.id, 1);
  };

  const rereadFiles = (files) =>
    setInput((prev) => `Vuelve a leer: ${files.map((f) => f.filename).join(", ")}. ${prev}`);

  const reportFailure = async (m) => {
    const job = outboxRef.current[m.id];
    try {
      const { data } = await api.post(`/cases/${job.caseId}/report-failure`, { message: job.text, error: m.delivery?.error || "" });
      patchMessage(m.id, { delivery: { ...m.delivery, reported: true } });
      toast.success(data.message);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };

  return { input, setInput, pendingFiles, setPendingFiles, sending, writing, sendMessage, retryMessage, rereadFiles, reportFailure };
};
