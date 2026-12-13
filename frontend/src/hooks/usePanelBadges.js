import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export const usePanelBadges = () => {
  const [mailUnread, setMailUnread] = useState(0);
  const [perfLevel, setPerfLevel] = useState("normal");
  const [pendingInvoices, setPendingInvoices] = useState(0);

  useEffect(() => {
    const check = () => {
      api.get("/admin/mail/meta").then(({ data }) => setMailUnread(data.unread)).catch(() => {});
      api.get("/admin/performance/status").then(({ data }) => setPerfLevel(data.level)).catch(() => {});
      api.get("/admin/invoices/pending-count").then(({ data }) => setPendingInvoices(data.count)).catch(() => {});
    };
    check();
    const timer = setInterval(check, 60000);
    window.addEventListener("invoices-changed", check);
    return () => {
      clearInterval(timer);
      window.removeEventListener("invoices-changed", check);
    };
  }, []);

  return { mailUnread, setMailUnread, perfLevel, pendingInvoices };
};
