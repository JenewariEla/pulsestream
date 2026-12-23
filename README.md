# PulseStream test log

| # | Claim tested | What I did | Expected | Result |
|---|--------------|-----------|----------|--------|
| 1 | Each batch has 500 rows | Grouped rows by batch_id | All counts = 500 | Pass |
| 2 | Rerunning load is idempotent | Cleared `load` only | Still 500 rows, newer loaded_at | Pass |
| 3 | Rerunning generate + downstream is idempotent | Cleared `generate` with downstream | Still 500 rows, new transaction IDs | Pass |
| 4 | A mismatch fails the run | Deleted 5 rows, cleared `verify` | Task fails with 500 vs 495 message; rerun of load heals it | Pass |
| 5 | Load is atomic | CSV with a duplicate ID | Load errors, original 500 rows remain | Pass |
| 6 | Data survives restart | `docker compose down` then `up -d` | Data intact, pipeline resumes | Pass |