"""Load one batch CSV into MySQL in a single transaction (delete, insert, commit)."""

import argparse
import csv
import os
from pathlib import Path

import pymysql

INSERT_SQL = """
    INSERT INTO transactions
        (transaction_id, batch_id, customer_id, transaction_type, amount,
         currency, status, channel, merchant_name, created_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


def get_connection() -> pymysql.connections.Connection:
    """Open a MySQL connection using environment variables, with autocommit OFF."""
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
        autocommit=False,
    )


def read_rows(csv_path: Path) -> list[tuple]:
    """Read the CSV and convert empty strings to None so MySQL stores real NULLs."""
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for record in csv.DictReader(f):
            rows.append(tuple(
                (value if value != "" else None) for value in (
                    record["transaction_id"], record["batch_id"], record["customer_id"],
                    record["transaction_type"], record["amount"], record["currency"],
                    record["status"], record["channel"], record["merchant_name"],
                    record["created_at"],
                )
            ))
    return rows


def load_batch(batch_id: str, csv_path: Path) -> int:
    """Replace the batch in MySQL with the CSV contents. Returns rows inserted."""
    rows = read_rows(csv_path)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM transactions WHERE batch_id = %s", (batch_id,))
            cur.executemany(INSERT_SQL, rows)
        conn.commit()          # delete + insert become permanent together
    except Exception:
        conn.rollback()        # any failure undoes both, so the old batch survives
        raise
    finally:
        conn.close()
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Load a batch CSV into MySQL.")
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--data-dir", default="data")
    args = parser.parse_args()

    csv_path = Path(args.data_dir) / f"{args.batch_id}.csv"
    inserted = load_batch(args.batch_id, csv_path)
    print(f"Loaded {inserted} rows for {args.batch_id}")


if __name__ == "__main__":
    main()