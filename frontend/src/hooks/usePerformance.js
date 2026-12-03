import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";

const LIVE_MS = 5000;
const SLOW_MS = 60000;

const usePolling = (fn, ms) => {
  useEffect(() => {
    const run = () => !document.hidden && fn();
    run();
    const timer = setInterval(run, ms);
    document.addEventListener("visibilitychange", run);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", run);
    };
  }, [fn, ms]);
};

export const usePerformance = (range) => {
  const [live, setLive] = useState(null);
  const [history, setHistory] = useState(null);
  const [alerts, setAlerts] = useState(null);
  const [error, setError] = useState(false);

  const loadLive = useCallback(
    () =>
      api
        .get("/admin/performance/live")
        .then(({ data }) => {
          setLive(data);
          setError(false);
        })
        .catch(() => setError(true)),
    [],
  );

  const loadSlow = useCallback(() => {
    api.get("/admin/performance/history", { params: { range } }).then(({ data }) => setHistory(data)).catch(() => {});
    api.get("/admin/performance/alerts").then(({ data }) => setAlerts(data)).catch(() => {});
  }, [range]);

  usePolling(loadLive, LIVE_MS);
  usePolling(loadSlow, SLOW_MS);

  return { live, history: history?.range === range ? history : null, alerts, error };
};
