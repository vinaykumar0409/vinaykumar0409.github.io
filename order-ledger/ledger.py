"""Load and inspect a replay-safe SQLite order ledger. Python 3.9+, stdlib only."""

import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sqlite3


ROOT = Path(__file__).resolve().parent
FIELDS = {"event_id", "order_id", "revision", "occurred_at", "state", "amount_cents", "currency"}
STATES = {"placed", "paid", "refunded", "cancelled"}


class InvalidDelivery(ValueError):
    """The delivery cannot be admitted to the ledger."""


def open_ledger(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
    return db


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidDelivery("duplicate JSON key")
        result[key] = value
    return result


def parse_delivery(raw):
    try:
        event = json.loads(raw, object_pairs_hook=unique_keys)
    except json.JSONDecodeError as exc:
        raise InvalidDelivery("malformed JSON") from exc
    if not isinstance(event, dict) or set(event) != FIELDS:
        raise InvalidDelivery("unexpected or missing fields")
    for key in ("event_id", "order_id"):
        if not isinstance(event[key], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", event[key]):
            raise InvalidDelivery(f"invalid {key}")
    if type(event["revision"]) is not int or not 1 <= event["revision"] <= 2**31 - 1:
        raise InvalidDelivery("invalid revision")
    if type(event["amount_cents"]) is not int or not 0 <= event["amount_cents"] <= 10**12:
        raise InvalidDelivery("invalid amount_cents")
    if not isinstance(event["state"], str) or event["state"] not in STATES:
        raise InvalidDelivery("invalid order state")
    if event["currency"] != "USD":
        raise InvalidDelivery("unsupported currency")
    stamp = event["occurred_at"]
    if not isinstance(stamp, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", stamp):
        raise InvalidDelivery("invalid UTC timestamp")
    try:
        datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise InvalidDelivery("invalid UTC timestamp") from exc
    return event


def admit(db, event):
    payload = json.dumps(event, sort_keys=True, separators=(",", ":"))
    existing = db.execute("SELECT payload FROM events WHERE event_id=?", (event["event_id"],)).fetchone()
    if existing:
        if payload != existing["payload"]:
            raise InvalidDelivery("event ID conflict")
        return "duplicate"
    revision_key = (event["order_id"], event["revision"])
    revision_taken = db.execute("SELECT 1 FROM events WHERE order_id=? AND revision=?", revision_key)
    if revision_taken.fetchone():
        raise InvalidDelivery("order revision conflict")
    db.execute("""
        INSERT INTO events (event_id, order_id, revision, occurred_at, state, amount_cents, currency, payload)
        VALUES (:event_id, :order_id, :revision, :occurred_at, :state, :amount_cents, :currency, :payload)
    """, dict(event, payload=payload))
    cursor = db.execute("""
        INSERT INTO heads (order_id, revision) VALUES (?, ?)
        ON CONFLICT(order_id) DO UPDATE SET revision=excluded.revision
        WHERE excluded.revision > heads.revision
    """, revision_key)
    return "applied" if cursor.rowcount else "history_only"


def ingest(db, deliveries):
    counts = Counter()
    with db:
        # Serialize the read/check/insert sequence across simultaneous imports.
        db.execute("BEGIN IMMEDIATE")
        for raw in deliveries:
            raw = raw.strip()
            if not raw:
                continue
            counts["deliveries"] += 1
            try:
                outcome = admit(db, parse_delivery(raw))
            except InvalidDelivery as exc:
                reason = str(exc)
                fingerprint = hashlib.sha256((reason + "\0" + raw).encode()).hexdigest()
                db.execute("""
                    INSERT INTO quarantine (fingerprint, reason, payload) VALUES (?, ?, ?)
                    ON CONFLICT(fingerprint) DO NOTHING
                """, (fingerprint, reason, raw))
                outcome = "quarantined"
            counts[outcome] += 1
    keys = ("deliveries", "applied", "history_only", "duplicate", "quarantined")
    return {key: counts[key] for key in keys}


def snapshot(db):
    totals = db.execute("""
        SELECT count(*) AS orders,
               count(CASE WHEN state='paid' THEN 1 END) AS paid_orders,
               coalesce(sum(CASE WHEN state='paid' THEN amount_cents END), 0) AS paid_cents
        FROM current_orders
    """).fetchone()
    return {
        **dict(totals),
        "unique_events": db.execute("SELECT count(*) FROM events").fetchone()[0],
        "quarantine_entries": db.execute("SELECT count(*) FROM quarantine").fetchone()[0],
        "current_orders": [dict(row) for row in db.execute("SELECT * FROM current_orders ORDER BY order_id")],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("ledger.sqlite"), help="SQLite database path")
    parser.add_argument("command", choices=("load", "report", "quarantine"))
    parser.add_argument("batches", type=Path, nargs="*", help="one or more NDJSON batches for load")
    args = parser.parse_args()
    if (args.command == "load") != bool(args.batches):
        parser.error("only load takes batch paths, and requires at least one")
    with closing(open_ledger(args.db)) as db:
        if args.command == "load":
            for path in args.batches:
                with path.open(encoding="utf-8") as batch:
                    counts = ingest(db, batch)
                print(json.dumps({"batch": path.name, **counts}))
        elif args.command == "report":
            print(json.dumps(snapshot(db), indent=2))
        else:
            rows = db.execute("SELECT reason, payload FROM quarantine ORDER BY reason, fingerprint")
            print(json.dumps([dict(row) for row in rows], indent=2))


if __name__ == "__main__":
    main()
