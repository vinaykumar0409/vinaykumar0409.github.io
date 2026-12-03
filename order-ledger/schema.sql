CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    occurred_at TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('placed', 'paid', 'refunded', 'cancelled')),
    amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
    currency TEXT NOT NULL CHECK (currency = 'USD'),
    payload TEXT NOT NULL,
    UNIQUE (order_id, revision)
);

-- Keep only a pointer to the highest known revision for each order.
CREATE TABLE IF NOT EXISTS heads (
    order_id TEXT PRIMARY KEY,
    revision INTEGER NOT NULL,
    FOREIGN KEY (order_id, revision) REFERENCES events(order_id, revision)
);

CREATE TABLE IF NOT EXISTS quarantine (
    fingerprint TEXT PRIMARY KEY,
    reason TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE VIEW IF NOT EXISTS current_orders AS
SELECT e.order_id, e.revision, e.state, e.amount_cents, e.currency,
       e.event_id, e.occurred_at
FROM heads AS h
JOIN events AS e ON e.order_id = h.order_id AND e.revision = h.revision;
