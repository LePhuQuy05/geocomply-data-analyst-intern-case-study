"""CSV boundary: read the case tables and reference snapshots into typed records."""

import csv
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path

from geofraud.models import (
    Customer,
    IpIntel,
    LocationReference,
    RuleDefinition,
    Transaction,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
GMT7 = timezone(timedelta(hours=7))

_TRANSACTION_COLUMNS = {
    "transaction_id",
    "customer",
    "timestamp_gmt7",
    "amount_vnd",
    "vendor",
    "latitude",
    "longitude",
    "ip_address",
    "device_id",
}
_CUSTOMER_COLUMNS = {"customer", "home", "usual_device", "what_we_know"}
_RULE_COLUMNS = {
    "rule",
    "logic",
    "flagged_per_day",
    "confirmed_fraud_among_flagged",
}
_IP_COLUMNS = {
    "ip_address",
    "is_valid",
    "country_code",
    "country_name",
    "city",
    "asn",
    "org",
    "source",
    "checked_at",
    "notes",
}
_LOCATION_COLUMNS = {
    "latitude",
    "longitude",
    "country_code",
    "city",
    "timezone",
    "location_type",
    "source",
    "notes",
}


def _resolve_path(filename: str, path: Path | None) -> Path:
    return DATA_DIR / filename if path is None else path


def _read_rows(path: Path, required_columns: set[str]) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or ())
        missing = required_columns - columns
        if missing:
            raise ValueError(
                f"{path.name} is missing required columns: {sorted(missing)}"
            )
        return list(reader)


def _optional(value: str) -> str | None:
    stripped = value.strip()
    return stripped or None


def _parse_transaction(row: dict[str, str]) -> Transaction:
    timestamp = datetime.strptime(
        row["timestamp_gmt7"].strip(), "%Y-%m-%d %H:%M"
    ).replace(tzinfo=GMT7)
    return Transaction(
        transaction_id=int(row["transaction_id"]),
        customer=row["customer"].strip(),
        timestamp_gmt7=timestamp,
        amount_vnd=int(row["amount_vnd"]),
        vendor=row["vendor"].strip(),
        latitude=float(row["latitude"]),
        longitude=float(row["longitude"]),
        ip_address=row["ip_address"].strip(),
        device_id=row["device_id"].strip(),
    )


def load_transactions(path: Path | None = None) -> tuple[Transaction, ...]:
    """Load transactions, failing loudly on malformed rows."""

    resolved = _resolve_path("transactions.csv", path)
    rows = _read_rows(resolved, _TRANSACTION_COLUMNS)
    transactions: list[Transaction] = []
    for line_number, row in enumerate(rows, start=2):
        try:
            transactions.append(_parse_transaction(row))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{resolved.name}:{line_number}: {exc}") from exc
    return tuple(transactions)


def load_customers(path: Path | None = None) -> tuple[Customer, ...]:
    resolved = _resolve_path("customers.csv", path)
    return tuple(
        Customer(
            customer=row["customer"].strip(),
            home=row["home"].strip(),
            usual_device=row["usual_device"].strip(),
            what_we_know=row["what_we_know"].strip(),
        )
        for row in _read_rows(resolved, _CUSTOMER_COLUMNS)
    )


def load_rules(path: Path | None = None) -> tuple[RuleDefinition, ...]:
    resolved = _resolve_path("rules.csv", path)
    return tuple(
        RuleDefinition(
            rule=row["rule"].strip(),
            logic=row["logic"].strip(),
            flagged_per_day=int(row["flagged_per_day"]),
            confirmed_fraud_among_flagged=int(row["confirmed_fraud_among_flagged"]),
        )
        for row in _read_rows(resolved, _RULE_COLUMNS)
    )


def load_ip_intel(path: Path | None = None) -> tuple[IpIntel, ...]:
    resolved = _resolve_path("ip_intel.csv", path)
    return tuple(
        IpIntel(
            ip_address=row["ip_address"].strip(),
            is_valid=row["is_valid"].strip().lower() == "true",
            country_code=_optional(row["country_code"]),
            country_name=_optional(row["country_name"]),
            city=_optional(row["city"]),
            asn=_optional(row["asn"]),
            org=_optional(row["org"]),
            source=row["source"].strip(),
            checked_at=row["checked_at"].strip(),
            notes=row["notes"].strip(),
        )
        for row in _read_rows(resolved, _IP_COLUMNS)
    )


def load_location_reference(
    path: Path | None = None,
) -> tuple[LocationReference, ...]:
    resolved = _resolve_path("location_reference.csv", path)
    return tuple(
        LocationReference(
            latitude=float(row["latitude"]),
            longitude=float(row["longitude"]),
            country_code=_optional(row["country_code"]),
            city=_optional(row["city"]),
            timezone=_optional(row["timezone"]),
            location_type=row["location_type"].strip(),
            source=row["source"].strip(),
            notes=row["notes"].strip(),
        )
        for row in _read_rows(resolved, _LOCATION_COLUMNS)
    )


def index_by_transaction_id(
    transactions: Sequence[Transaction],
) -> dict[int, Transaction]:
    return {transaction.transaction_id: transaction for transaction in transactions}
