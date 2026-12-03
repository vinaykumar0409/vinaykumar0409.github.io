"""Rebuild the order-grain model and check it against the original seed rows."""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def reconcile():
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, user_id INTEGER, order_date TEXT, status TEXT)")
        db.execute("CREATE TABLE payments(id INTEGER PRIMARY KEY, order_id INTEGER, payment_method TEXT, amount INTEGER)")
        for table in ("orders", "payments"):
            with (ROOT / "seeds" / f"raw_{table}.csv").open(newline="") as stream:
                reader = csv.reader(stream)
                next(reader)
                db.executemany(f"INSERT INTO {table} VALUES(?,?,?,?)", reader)
        db.executescript((ROOT / "model.sql").read_text())
        query = lambda sql: db.execute(sql).fetchone()[0]
        n = query("SELECT COUNT(*) FROM orders")
        joined = query("SELECT COUNT(*) FROM orders LEFT JOIN payments ON orders.id=payments.order_id")
        gross = query("SELECT SUM(amount) FROM payments")
        assert query("SELECT COUNT(*) FROM order_settlements") == n
        assert query("SELECT COUNT(DISTINCT order_id) FROM order_settlements") == n
        assert query("SELECT SUM(paid_cents) FROM order_settlements") == gross
        assert query("SELECT COUNT(*) FROM payments p LEFT JOIN orders o ON o.id=p.order_id WHERE o.id IS NULL") == 0
        print("Orders, raw joined rows, split orders, paid cents:", n, joined,
              query("SELECT COUNT(*) FROM order_settlements WHERE payment_count>1"), gross)
        for row in db.execute("SELECT status,COUNT(*),SUM(paid_cents) FROM order_settlements GROUP BY status ORDER BY status"):
            print(*row)
        print("Example split:",db.execute("SELECT * FROM order_settlements WHERE payment_count>1 ORDER BY order_id LIMIT 1").fetchone())
    finally:
        db.close()


if __name__ == "__main__":
    reconcile()
