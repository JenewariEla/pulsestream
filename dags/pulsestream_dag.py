"""PulseStream: generate -> load -> verify a batch of transactions every 5 minutes."""

from datetime import datetime, timedelta
from pathlib import Path

from airflow.decorators import dag, task

DATA_DIR = "/opt/airflow/data"
ROWS_PER_BATCH = 500


def make_batch_id(run_time) -> str:
    """Same run time -> same batch ID. This is what makes reruns idempotent."""
    return f"batch_{run_time.strftime('%Y%m%dT%H%M%S')}"


@dag(
    dag_id="pulsestream",
    description="Create, load and verify 500 Kitebridge transactions every 5 minutes",
    schedule="*/5 * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=30)},
    tags=["kitebridge", "etl"],
)
def pulsestream():
    @task
    def generate(data_interval_end=None):
        from generator import generate_batch

        batch_id = make_batch_id(data_interval_end)
        path = generate_batch(batch_id, data_interval_end, ROWS_PER_BATCH, DATA_DIR)
        print(f"Generated {ROWS_PER_BATCH} rows -> {path}")

    @task
    def load(data_interval_end=None):
        from loader import load_batch

        batch_id = make_batch_id(data_interval_end)
        inserted = load_batch(batch_id, Path(DATA_DIR) / f"{batch_id}.csv")
        print(f"Loaded {inserted} rows for {batch_id}")

    @task(retries=0)  # a count mismatch is not a temporary glitch, so fail at once
    def verify(data_interval_end=None):
        from verifier import verify_batch

        batch_id = make_batch_id(data_interval_end)
        count = verify_batch(batch_id, Path(DATA_DIR) / f"{batch_id}.csv")
        print(f"Verified {count} rows for {batch_id}")

    generate() >> load() >> verify()


pulsestream()