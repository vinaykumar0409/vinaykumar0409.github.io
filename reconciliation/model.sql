-- One row per order, including orders without a matching payment.
CREATE VIEW order_settlements AS
WITH payment_totals AS (
    SELECT order_id, COUNT(*) AS payment_count, SUM(amount) AS paid_cents
    FROM payments GROUP BY order_id
)
SELECT o.id AS order_id, o.status,
       COALESCE(p.payment_count, 0) AS payment_count,
       COALESCE(p.paid_cents, 0) AS paid_cents
FROM orders AS o
LEFT JOIN payment_totals AS p ON p.order_id = o.id;
