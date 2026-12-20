"""Run the required shared-device SQL against the source transactions."""

import sqlite3
from collections.abc import Sequence
from pathlib import Path

from geofraud.models import Transaction

SQL_PATH = Path(__file__).resolve().parents[1] / "sql" / "shared_devices.sql"


def run_shared_devices_query(
    transactions: Sequence[Transaction], sql_path: Path | None = None
) -> tuple[dict[str, object], ...]:
    """Load transactions into in-memory SQLite and execute the shared SQL file."""

    path = SQL_PATH if sql_path is None else sql_path
    query = path.read_text(encoding="utf-8")
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    try:
        connection.execute(
            """
            CREATE TABLE transactions (
                transaction_id INTEGER NOT NULL,
                customer TEXT NOT NULL,
                device_id TEXT NOT NULL
            )
            """
        )
        connection.executemany(
            "INSERT INTO transactions (transaction_id, customer, device_id) "
            "VALUES (?, ?, ?)",
            [
                (item.transaction_id, item.customer, item.device_id)
                for item in transactions
            ],
        )
        rows = connection.execute(query).fetchall()
        return tuple(dict(row) for row in rows)
    finally:
        connection.close()
