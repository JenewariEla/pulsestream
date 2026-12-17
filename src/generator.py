"""Generate a batch of synthetic Kitebridge transactions and save it as a CSV."""

import argparse
import csv
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from faker import Faker

# Column order matches the MySQL table (loaded_at is excluded: the database sets it).
COLUMNS = [
    "transaction_id",
    "batch_id",
    "customer_id",
    "transaction_type",
    "amount",
    "currency",
    "status",
    "channel",
    "merchant_name",
    "created_at",
]

# transaction type -> (weight, min amount, max amount)
TRANSACTION_TYPES = {
    "deposit":          (30, 1000.00, 250000.00),
    "transfer":         (25, 500.00, 150000.00),
    "bill_payment":     (15, 1000.00, 60000.00),
    "airtime":          (15, 100.00, 5000.00),
    "merchant_payment": (15, 200.00, 80000.00),
}

STATUSES = {"completed": 90, "pending": 7, "failed": 3}
CHANNELS = ["mobile_app", "card", "ussd", "web"]
CURRENCIES = {"NGN": 90, "USD": 7, "GBP": 3}

fake = Faker()


def make_transaction(batch_id: str, batch_time: datetime) -> dict:
    """Build one synthetic transaction as a dictionary."""
    tx_type = random.choices(
        list(TRANSACTION_TYPES), weights=[v[0] for v in TRANSACTION_TYPES.values()]
    )[0]
    _, low, high = TRANSACTION_TYPES[tx_type]

    # Spread transactions over the 5 minutes before the batch time.
    created_at = batch_time - timedelta(seconds=random.randint(0, 299))

    return {
        "transaction_id": str(uuid.uuid4()),
        "batch_id": batch_id,
        "customer_id": f"CUST{random.randint(1, 2000):05d}",
        "transaction_type": tx_type,
        "amount": f"{random.uniform(low, high):.2f}",
        "currency": random.choices(list(CURRENCIES), weights=list(CURRENCIES.values()))[0],
        "status": random.choices(list(STATUSES), weights=list(STATUSES.values()))[0],
        "channel": "card" if tx_type == "merchant_payment" else random.choice(CHANNELS),
        "merchant_name": fake.company()[:100] if tx_type == "merchant_payment" else "",
        "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


def generate_batch(batch_id: str, batch_time: datetime, rows: int = 500,
                   output_dir: str = "data") -> Path:
    """Write `rows` transactions to <output_dir>/<batch_id>.csv and return the path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{batch_id}.csv"

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for _ in range(rows):
            writer.writerow(make_transaction(batch_id, batch_time))

    return path


def main() -> None:
    now = datetime.now(timezone.utc)
    parser = argparse.ArgumentParser(description="Generate a batch of transactions.")
    parser.add_argument("--batch-id", default=f"batch_{now:%Y%m%dT%H%M%S}")
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--output-dir", default="data")
    args = parser.parse_args()

    path = generate_batch(args.batch_id, now, args.rows, args.output_dir)
    print(f"Wrote {args.rows} rows to {path}")


if __name__ == "__main__":
    main()