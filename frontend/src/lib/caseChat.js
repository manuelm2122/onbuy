import { BACKEND_URL, formatApiErrorDetail } from "@/lib/api";

const chatError = (message, retryable, status, auto = retryable) => Object.assign(new Error(message), { retryable, status, auto });
const ERROR_MARK = /\[ERROR(!?)\]/;
const KEEPALIVE = /\u200b/g;

export const newClientMsgId = () => `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;

export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export async function postCaseChat({ caseId, text, files, clientMsgId, onChunk }) {
  const fd = new FormData();
  fd.append("text", text);
  fd.append("client_msg_id", clientMsgId);
  files.forEach((f) => fd.append("files", f));
  let res;
  try {
    res = await fetch(`${BACKEND_URL}/api/cases/${caseId}/chat`, { method: "POST", credentials: "include", body: fd });
  } catch {
    throw chatError("No hubo conexión con el servidor", true);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const message = body.detail ? formatApiErrorDetail(body.detail) : `El servidor respondió con error ${res.status}`;
    throw chatError(message, res.status >= 500 || res.status === 408, res.status);
  }
  let acc = "";
  try {
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      acc += decoder.decode(value, { stream: true }).replace(KEEPALIVE, "");
      onChunk(acc.split(ERROR_MARK)[0]);
    }
  } catch {
    throw chatError("La conexión se cortó mientras llegaba la respuesta", true);
  }
  const failure = acc.match(ERROR_MARK);
  if (failure) {
    const message = acc.slice(failure.index + failure[0].length).trim() || "La respuesta se interrumpió";
    throw chatError(message, true, undefined, !failure[1]);
  }
  if (!acc.trim()) throw chatError("El agente no devolvió respuesta", true);
  return acc;
}
