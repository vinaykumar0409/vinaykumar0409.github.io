"""Regenerate the four consecutive demo checkpoints and their audit reports."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3

from ledger import ROOT, ingest, open_ledger, snapshot


def export(output):
    output.mkdir(exist_ok=True, parents=True)
    reports = {}
    with closing(open_ledger(":memory:")) as db:
        for stage in ("empty", "base", "late", "bad"):
            counts = {}
            if stage != "empty":
                with (ROOT / "fixtures" / f"{stage}.ndjson").open(encoding="utf-8") as batch:
                    counts = ingest(db, batch)
            reports[stage] = {"batch": counts, "state": snapshot(db)}
            with closing(sqlite3.connect(output / f"{stage}.sqlite")) as checkpoint:
                db.backup(checkpoint)
    (output / "reports.json").write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    export(Path(__file__).resolve().parent / "export")
