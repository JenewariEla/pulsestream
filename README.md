# PulseStream

A self-running data pipeline for **Kitebridge Payments** (a fictional fintech). Every five minutes it generates 500 synthetic transactions, loads them into MySQL in a single safe transaction, and verifies the result. The whole system runs in Docker.

![Airflow graph view](docs/images/airflow-graph.jpeg)

## The problem

Kitebridge's transactions were collected by a script an engineer ran by hand. Dashboards went stale, and nobody could say which records had arrived. PulseStream replaces that with a scheduled, verified, repeatable pipeline.

## Architecture

```mermaid
flowchart LR
    subgraph Airflow["Airflow DAG: every 5 min, max 1 active run"]
        G[generate] --> L[load] --> V[verify]
    end
    G -->|writes| CSV[(batch CSV<br/>500 rows)]
    CSV -->|read by| L
    L -->|"DELETE + INSERT + COMMIT<br/>(one transaction)"| M[(MySQL)]
    V -->|"CSV row count = MySQL row count?"| M
    V -.reads.-> CSV
    PMA[phpMyAdmin] --> M
    Airflow --- PG[(Postgres<br/>Airflow metadata)]
```

| Component | Role |
|---|---|
| Python + Faker | Create realistic synthetic transactions |
| Apache Airflow 2.10 | Schedule and order the tasks, retry and track state |
| PyMySQL | Load each batch in one transaction |
| MySQL 8 | Stores the business data |
| phpMyAdmin | Inspect the data and run SQL |
| Postgres 16 | Airflow's own metadata database |
| Docker Compose | Runs everything with one command |

## Key design decisions

- **Idempotent loads.** The batch ID comes from the Airflow run's data interval, not the clock. A rerun gets the same ID, and the loader deletes and re-inserts that batch inside one transaction, so reruns never create duplicates.
- **Atomic loading.** If any insert fails, the transaction rolls back, so the previous good batch survives.
- **Independent verification.** After each load, the CSV row count is compared with the MySQL row count. A mismatch raises an error and fails the run.
- **No overlapping runs.** `max_active_runs=1` and `catchup=False`.
- **Logic separate from orchestration.** `src/` is plain Python that can run without Airflow. The DAG only orchestrates.
- **`DECIMAL` for money and real `NULL`s** for missing merchant names.

## Project structure

```
dags/pulsestream_dag.py   Airflow DAG: generate >> load >> verify
src/generator.py          Faker batch generator
src/loader.py             PyMySQL transactional loader
src/verifier.py           Row-count verification
sql/01_create_tables.sql  Table definition (runs on first MySQL start)
sql/02_business_queries.sql  Example analysis queries
docs/TESTING.md           Test log
docker-compose.yml        All services
Dockerfile                Airflow image with project dependencies
```

## Getting started

Requirements: Docker Desktop (4 GB+ memory) and Git.

```bash
git clone https://github.com/JenewariEla/pulsestream.git
cd pulsestream
cp .env.example .env      # then edit .env and set your own passwords
docker compose up -d
```

Generate an Airflow secret key for `.env` with:
`python -c "import secrets; print(secrets.token_hex(32))"`

| Service | URL |
|---|---|
| Airflow | http://localhost:8080 |
| phpMyAdmin | http://localhost:8081 |

Log in to Airflow with the admin credentials from your `.env`. The `pulsestream` DAG starts automatically, and a new batch of 500 rows lands every five minutes.

## Verifying it works

```sql
SELECT batch_id, COUNT(*) AS rows_in_batch, MAX(loaded_at) AS loaded_at
FROM transactions
GROUP BY batch_id
ORDER BY loaded_at DESC;
```

Every batch should show 500 rows. See [docs/TESTING.md](docs/TESTING.md) for the full test log, including rerun, forced-mismatch and rollback tests.

## Limitations and next steps

- Row counts catch missing or extra rows but not wrong values. Checksums and null-rate checks would be stronger.
- Batches pass between tasks as local CSV files. Multiple workers would need shared storage such as S3.
- Automated pytest tests, GitHub Actions CI and failure alerts (email or Slack) are the next additions.
- Amounts mix NGN, USD and GBP, so real analysis should group by `currency`.


# PulseStream test log

| # | Claim tested | What I did | Expected | Result |
|---|--------------|-----------|----------|--------|
| 1 | Each batch has 500 rows | Grouped rows by batch_id | All counts = 500 | Pass |
| 2 | Rerunning load is idempotent | Cleared `load` only | Still 500 rows, newer loaded_at | Pass |
| 3 | Rerunning generate + downstream is idempotent | Cleared `generate` with downstream | Still 500 rows, new transaction IDs | Pass |
| 4 | A mismatch fails the run | Deleted 5 rows, cleared `verify` | Task fails with 500 vs 495 message; rerun of load heals it | Pass |
| 5 | Load is atomic | CSV with a duplicate ID | Load errors, original 500 rows remain | Pass |
| 6 | Data survives restart | `docker compose down` then `up -d` | Data intact, pipeline resumes | Pass |

## Author

Jenewari Ella, built as a learning project in data engineering.
