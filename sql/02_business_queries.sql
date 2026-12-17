-- Rows per batch (are all batches complete?)
SELECT batch_id, COUNT(*) AS rows_in_batch, MAX(loaded_at) AS loaded_at
FROM transactions
GROUP BY batch_id
ORDER BY loaded_at DESC;

-- Transaction value by type, completed transactions only
SELECT transaction_type, COUNT(*) AS tx_count, SUM(amount) AS total_amount
FROM transactions
WHERE status = 'completed'
GROUP BY transaction_type
ORDER BY total_amount DESC;

-- Failure rate by channel
SELECT channel,
       COUNT(*) AS total,
       SUM(status = 'failed') AS failed,
       ROUND(100 * SUM(status = 'failed') / COUNT(*), 2) AS failure_pct
FROM transactions
GROUP BY channel;