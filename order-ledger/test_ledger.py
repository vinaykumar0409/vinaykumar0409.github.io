from contextlib import closing
import json
import unittest

from ledger import ROOT, ingest, open_ledger, snapshot


def fixture(stage):
    return (ROOT / "fixtures" / f"{stage}.ndjson").read_text(encoding="utf-8").splitlines()


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.db = open_ledger(":memory:")
        self.addCleanup(self.db.close)

    def test_paid_balance_follows_latest_revision(self):
        base = ingest(self.db, fixture("base"))
        self.assertEqual((base["applied"], base["duplicate"]), (5, 1))
        self.assertEqual(snapshot(self.db)["paid_cents"], 11750)
        late = ingest(self.db, fixture("late"))
        self.assertEqual((late["applied"], late["history_only"]), (1, 1))
        result = snapshot(self.db)
        self.assertEqual((result["orders"], result["paid_orders"], result["paid_cents"]), (3, 1, 8000))
        self.assertEqual(result["unique_events"], 7)

    def test_full_replay_preserves_snapshot_and_quarantine(self):
        deliveries = sum((fixture(stage) for stage in ("base", "late", "bad")), [])
        ingest(self.db, deliveries)
        before = snapshot(self.db)
        self.assertEqual(before["quarantine_entries"], 2)
        replay = ingest(self.db, deliveries)
        self.assertEqual((replay["duplicate"], replay["quarantined"]), (8, 2))
        self.assertEqual(snapshot(self.db), before)

    def test_valid_messages_converge_in_reverse_arrival_order(self):
        rows = fixture("base") + fixture("late")
        ingest(self.db, rows)
        with closing(open_ledger(":memory:")) as reverse_db:
            ingest(reverse_db, reversed(rows))
            self.assertEqual(snapshot(self.db), snapshot(reverse_db))

    def test_distinct_id_cannot_claim_an_existing_order_revision(self):
        row = json.loads(fixture("base")[0])
        ingest(self.db, [json.dumps(row)])
        row.update(event_id="other", amount_cents=500)
        ingest(self.db, [json.dumps(row)])
        reason = self.db.execute("SELECT reason FROM quarantine").fetchone()[0]
        self.assertEqual(reason, "order revision conflict")
        self.assertEqual(snapshot(self.db)["current_orders"][0]["amount_cents"], 8000)

    def test_bad_rows_do_not_poison_the_batch(self):
        row = json.loads(fixture("base")[0])
        broken = ["{", '{"a":1,"a":2}', json.dumps(dict(row, amount_cents=True)),
                  json.dumps(dict(row, occurred_at="2026-02-31T00:00:00Z"))]
        result = ingest(self.db, broken + [json.dumps(row)])
        self.assertEqual((result["quarantined"], result["applied"]), (4, 1))

    def test_stream_error_rolls_back_entire_batch(self):
        def interrupted_stream():
            yield fixture("base")[0]
            raise OSError("input stream interrupted")
        with self.assertRaises(OSError):
            ingest(self.db, interrupted_stream())
        self.assertEqual(snapshot(self.db)["orders"], 0)
        self.assertEqual(snapshot(self.db)["unique_events"], 0)


if __name__ == "__main__":
    unittest.main()
