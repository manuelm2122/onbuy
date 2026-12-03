"""Reglas de avisos del monitor de rendimiento, con una base de datos simulada en memoria."""
import sys
import asyncio
from pathlib import Path
from datetime import datetime, timezone, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import perf_monitor as pm  # noqa: E402

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


class FakeCursor:
    def __init__(self, docs):
        self.docs = docs

    async def to_list(self, n):
        return self.docs[:n]


class FakeCollection:
    def __init__(self):
        self.docs = []

    def _match(self, doc, query):
        for key, cond in query.items():
            if isinstance(cond, dict):
                if not doc.get(key) > cond["$gt"]:
                    return False
            elif doc.get(key) != cond:
                return False
        return True

    def find(self, query):
        return FakeCursor([d for d in self.docs if self._match(d, query)])

    async def find_one(self, query):
        return next((dict(d) for d in self.docs if self._match(d, query)), None)

    async def count_documents(self, query):
        return len([d for d in self.docs if self._match(d, query)])

    async def insert_one(self, doc):
        doc.setdefault("_id", len(self.docs) + 1)
        self.docs.append(dict(doc))
        return type("Result", (), {"inserted_id": doc["_id"]})()

    async def update_one(self, query, update):
        doc = next(d for d in self.docs if self._match(d, query))
        doc.update(update.get("$set", {}))
        for key, value in update.get("$addToSet", {}).items():
            if value not in doc[key]:
                doc[key].append(value)


class FakeDb:
    def __init__(self):
        self.perf_samples = FakeCollection()
        self.perf_alerts = FakeCollection()


def run(scenario):
    async def main():
        sent = []

        async def fake_send(to, subject, html, **_):
            sent.append(subject)
            return {"status": "sent"}

        real_db, real_send = pm.db, pm.send_email
        pm.db, pm.send_email = FakeDb(), fake_send
        try:
            return await scenario(pm.db, sent)
        finally:
            pm.db, pm.send_email = real_db, real_send

    return asyncio.run(main())


async def feed(db, minute, cpu=10, memory=10, disk=10):
    ts = T0 + timedelta(minutes=minute)
    sample = {"_id": ts, "ts": ts, "cpu": cpu, "memory": memory, "disk": disk}
    await db.perf_samples.insert_one(sample)
    await pm.evaluate_alerts(sample)


def test_cpu_needs_ten_sustained_minutes():
    async def scenario(db, sent):
        for m in range(9):
            await feed(db, m, cpu=85)
        assert await db.perf_alerts.count_documents({}) == 0
        await feed(db, 9, cpu=85)
        alert = await db.perf_alerts.find_one({"resource": "cpu"})
        assert alert["level"] == "warning" and alert["ended_at"] is None
        assert len(sent) == 1 and "Atención" in sent[0] and "CPU" in sent[0] and "80" in sent[0]

    run(scenario)


def test_short_spike_does_not_alert():
    async def scenario(db, sent):
        for m in range(30):
            await feed(db, m, cpu=99 if m % 10 < 5 else 20, memory=95 if m == 12 else 30)
        assert await db.perf_alerts.count_documents({}) == 0 and sent == []

    run(scenario)


def test_escalation_reminder_and_recovery():
    async def scenario(db, sent):
        for m in range(10):
            await feed(db, m, memory=85)
        for m in range(10, 20):
            await feed(db, m, memory=95)
        assert len(sent) == 2 and "Crítico" in sent[1] and "90" in sent[1]
        for m in range(20, 20 + 6 * 60 - 1):
            await feed(db, m, memory=95)
        assert len(sent) == 2
        await feed(db, 20 + 6 * 60, memory=95)
        assert len(sent) == 3 and sent[2].startswith("[OnBuySolutions] Recordatorio")
        base = 20 + 6 * 60 + 1
        for m in range(base, base + 9):
            await feed(db, m, memory=40)
        assert (await db.perf_alerts.find_one({"resource": "memory"}))["ended_at"] is None
        await feed(db, base + 9, memory=40)
        alert = await db.perf_alerts.find_one({"resource": "memory"})
        assert alert["ended_at"] is not None and alert["max_level"] == "critical" and alert["peak"] == 95
        assert len(sent) == 3

    run(scenario)


def test_disk_alerts_immediately():
    async def scenario(db, sent):
        await feed(db, 0, disk=81)
        assert len(sent) == 1 and "Disco" in sent[0] and "Atención" in sent[0]
        await feed(db, 1, disk=79)
        assert (await db.perf_alerts.find_one({"resource": "disk"}))["ended_at"] is None
        await feed(db, 2, disk=92)
        assert len(sent) == 2 and "Crítico" in sent[1]
        await feed(db, 3, disk=70)
        assert (await db.perf_alerts.find_one({"resource": "disk"}))["ended_at"] is not None
        assert len(sent) == 2

    run(scenario)


def test_activity_window():
    pm._requests.clear()
    import time
    now = time.time()
    pm._requests.extend([(now - 5, 100.0, False), (now - 4, 300.0, True), (now - 500, 9000.0, True)])
    act = pm.activity(60)
    assert act["rpm"] == 2 and act["avg_ms"] == 200.0 and act["max_ms"] == 300.0
    assert act["errors"] == 1 and act["error_rate"] == 50.0
    pm._requests.clear()
