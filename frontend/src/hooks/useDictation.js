import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";

const NO_LIVE = ["network", "service-not-allowed", "language-not-supported", "audio-capture"];
const MAX_RECORD_MS = 180000;
const liveApi = () => window.SpeechRecognition || window.webkitSpeechRecognition;
const join = (a, b) => `${a} ${b}`.trim();

export const dictationSupported = () => !!(liveApi() || (navigator.mediaDevices?.getUserMedia && window.MediaRecorder));

export const useDictation = ({ caseId, onText }) => {
  const [state, setState] = useState("idle");
  const ref = useRef({ live: true });
  const onTextRef = useRef(onText);
  onTextRef.current = onText;

  const record = async (done) => {
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      toast.error("No se pudo usar el micrófono. Revisa el permiso en tu navegador.");
      setState("idle");
      return;
    }
    const recorder = new MediaRecorder(stream);
    const chunks = [];
    recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    recorder.onstop = async () => {
      clearTimeout(ref.current.timer);
      stream.getTracks().forEach((t) => t.stop());
      setState("processing");
      try {
        const fd = new FormData();
        fd.append("file", new Blob(chunks, { type: recorder.mimeType }), "dictado");
        const { data } = await api.post(`/cases/${caseId}/dictation`, fd, { timeout: 120000 });
        onTextRef.current(join(done, data.text));
      } catch (err) {
        toast.error(formatApiErrorDetail(err.response?.data?.detail));
      }
      setState("idle");
    };
    recorder.start();
    ref.current.stop = () => recorder.state === "recording" && recorder.stop();
    ref.current.timer = setTimeout(ref.current.stop, MAX_RECORD_MS);
    setState("recording");
  };

  const listen = (done) => {
    const recognition = new (liveApi())();
    let heard = "";
    let fallback = false;
    let stopped = false;
    recognition.lang = "es-PE";
    recognition.interimResults = true;
    recognition.onresult = (e) => {
      heard = Array.from(e.results).map((r) => r[0].transcript).join(" ").trim();
      onTextRef.current(join(done, heard));
    };
    recognition.onerror = (e) => {
      if (NO_LIVE.includes(e.error)) fallback = true;
      else if (e.error === "not-allowed") toast.error("Permite el uso del micrófono en tu navegador para dictar.");
    };
    recognition.onend = () => {
      if (fallback && window.MediaRecorder) {
        ref.current.live = false;
        toast.info("Tu navegador no dicta en vivo: habla y toca detener; convertiremos tu voz en texto.");
        record(done);
      } else if (heard && !stopped) listen(join(done, heard));
      else setState("idle");
    };
    ref.current.stop = () => {
      stopped = true;
      recognition.stop();
    };
    recognition.start();
    setState("listening");
  };

  useEffect(() => () => ref.current.stop?.(), []);

  return {
    state,
    start: () => (ref.current.live && liveApi() ? listen("") : record("")),
    stop: () => ref.current.stop?.(),
  };
};
