-- Part 1.3: devices used by more than one customer.
-- Table expected: transactions(transaction_id INTEGER, customer TEXT, device_id TEXT).
-- Run it with the repository's small SQLite runner:
--   python -m geofraud --sql
-- or load data/transactions.csv into a SQLite table named transactions first.
SELECT
    device_id,
    COUNT(DISTINCT customer) AS customer_count,
    GROUP_CONCAT(DISTINCT customer) AS customers,
    COUNT(*) AS transaction_count,
    GROUP_CONCAT(transaction_id) AS transaction_ids
FROM transactions
GROUP BY device_id
HAVING COUNT(DISTINCT customer) > 1
ORDER BY customer_count DESC, transaction_count DESC, device_id;
