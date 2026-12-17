"""Verify a loaded batch: MySQL row count must equal the CSV row count."""

import argparse
import csv
import sys
from pathlib import Path

from loader import get_connection


class VerificationError(Exception):
    """Raised when the database does not match the source file."""


def count_csv_rows(csv_path: Path) -> int:
    """Count data rows in the CSV (the header is not counted)."""
    with open(csv_path, newline="", encoding="utf-8") as f:
        return sum(1 for _ in csv.DictReader(f))


def count_db_rows(batch_id: str) -> int:
    """Count rows in MySQL for this batch."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM transactions WHERE batch_id = %s", (batch_id,)
            )
            return cur.fetchone()[0]
    finally:
        conn.close()


def verify_batch(batch_id: str, csv_path: Path) -> int:
    """Return the verified row count, or raise VerificationError on a mismatch."""
    expected = count_csv_rows(csv_path)
    actual = count_db_rows(batch_id)
    if expected != actual:
        raise VerificationError(
            f"Batch {batch_id}: CSV has {expected} rows but MySQL has {actual}"
        )
    return actual


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify a loaded batch.")
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--data-dir", default="data")
    args = parser.parse_args()

    csv_path = Path(args.data_dir) / f"{args.batch_id}.csv"
    try:
        count = verify_batch(args.batch_id, csv_path)
    except VerificationError as err:
        print(f"VERIFICATION FAILED: {err}")
        sys.exit(1)
    print(f"Verified {count} rows for {args.batch_id}")


if __name__ == "__main__":
    main()