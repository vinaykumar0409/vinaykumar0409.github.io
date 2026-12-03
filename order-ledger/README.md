# Order Ledger

A small, runnable data engineering project for Vinay Kumar Kosgi's portfolio. A Python loader ingests synthetic order snapshots into SQLite. It retains valid history, maintains the latest order state and records rejected inputs for inspection. All fixtures are synthetic and all amounts are USD cents.

## Run locally

Requires Python 3.9+ with SQLite 3.24+ and the standard library. Run these commands in the project directory.

```sh
python ledger.py --db orders.sqlite load fixtures/base.ndjson
python ledger.py --db orders.sqlite report
python ledger.py --db orders.sqlite load fixtures/late.ndjson fixtures/bad.ndjson
python ledger.py --db orders.sqlite report
python ledger.py --db orders.sqlite quarantine
python -m unittest -v
```

The first batch has six deliveries, including one exact duplicate. Five enter the event history. The latest snapshots show three orders, two paid, with a paid balance of $117.50.

The late batch contains two useful cases. For OL-1042, revision 2 reports $76.00 and arrives after revision 3 ($80.00). The loader records the earlier snapshot in history and preserves revision 3 as the current order. For OL-1043, the newer refund removes $37.50 from the current paid balance. One order is now paid for $80.00.

The final batch contains a negative amount and a previously used event ID with an altered amount. Both land in quarantine. Repeating all three batches leaves seven accepted events, two distinct quarantine records and the same order states.

## Data model

Each message is a complete snapshot with a stable event ID and a source-assigned order revision. A revision can skip numbers. Reconstructing current state by the highest revision works here because each event includes the full order. Arrival time does not determine precedence.

* `events` retains valid snapshots and enforces unique event IDs and order revisions.
* `heads` points to the largest accepted revision for each order. Its foreign key refers to the stored snapshot.
* `current_orders` joins each head to its event for consumers.
* `quarantine` records the raw input and rejection reason. A fingerprint prevents exact repeats from growing the table.

The loader canonicalizes valid JSON before comparing duplicate event IDs. Reordered fields or changed whitespace therefore replay cleanly. A conflicting ID or revision keeps the first valid record and places the next conflicting record in quarantine for investigation. For conflict-free input, the current order projection converges across delivery orders.

Each file is a single transaction. A stream failure rolls back its entire batch, and another writer waits for the current import. Invalid records are isolated while other deliveries in the same file continue. This is a single-writer demonstration with local persistence. The current paid balance sums the snapshots in the paid state and does not represent lifetime receipts.

## Inspect the exact records

Open a bundled checkpoint under `../lab/data/` in a SQLite viewer, or query your local database after running the loader. Running `python export_demo.py` also creates fresh copies in this directory under `export/`.

```sql
SELECT order_id, revision, state, amount_cents
FROM current_orders ORDER BY order_id;

SELECT revision, occurred_at, state, amount_cents
FROM events WHERE order_id = 'OL-1042' ORDER BY revision;

SELECT reason, payload FROM quarantine ORDER BY reason;
```

`python export_demo.py` regenerates the empty, base, late and bad checkpoint databases in order and records their metrics in `export/reports.json`. The six regression tests cover retries, refunds, out-of-order arrival, identity collisions, invalid inputs and interrupted streams.

Original implementation prepared with AI assistance for this portfolio. Distributed under the MIT license in `LICENSE`.
