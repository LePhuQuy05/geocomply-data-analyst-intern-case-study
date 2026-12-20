"""Data-quality checks: flag impossible values without silently fixing them."""

import ipaddress
import math
import re
from collections.abc import Sequence

from geofraud.models import QualityIssue, Transaction

_MAC_RE = re.compile(r"^[0-9A-F]{2}(?::[0-9A-F]{2}){5}$")
_UUID_RE = re.compile(r"^[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}$")


def is_valid_latitude(value: float) -> bool:
    return math.isfinite(value) and -90.0 <= value <= 90.0


def is_valid_longitude(value: float) -> bool:
    return math.isfinite(value) and -180.0 <= value <= 180.0


def is_valid_coordinate(latitude: float, longitude: float) -> bool:
    return is_valid_latitude(latitude) and is_valid_longitude(longitude)


def parse_ipv4(value: str) -> ipaddress.IPv4Address | None:
    """Return a parsed IPv4 address, or None for anything that is not valid IPv4."""

    try:
        return ipaddress.IPv4Address(value.strip())
    except (ipaddress.AddressValueError, ValueError):
        return None


def is_valid_device_id(value: str) -> bool:
    """Accept the two formats used in the source data: MAC or UUID."""

    normalized = value.strip().upper()
    return bool(_MAC_RE.fullmatch(normalized) or _UUID_RE.fullmatch(normalized))


def validate_transaction(transaction: Transaction) -> tuple[QualityIssue, ...]:
    """Return every quality issue for one transaction; never mutate the input."""

    issues: list[QualityIssue] = []
    if transaction.transaction_id <= 0:
        issues.append(
            QualityIssue(
                transaction.transaction_id,
                "transaction_id",
                str(transaction.transaction_id),
                "invalid_transaction_id",
                "transaction_id must be a positive integer",
            )
        )
    if transaction.amount_vnd <= 0:
        issues.append(
            QualityIssue(
                transaction.transaction_id,
                "amount_vnd",
                str(transaction.amount_vnd),
                "invalid_amount",
                "amount must be positive",
            )
        )
    if not is_valid_latitude(transaction.latitude):
        issues.append(
            QualityIssue(
                transaction.transaction_id,
                "latitude",
                str(transaction.latitude),
                "invalid_latitude",
                "latitude must be finite and between -90 and 90",
            )
        )
    if not is_valid_longitude(transaction.longitude):
        issues.append(
            QualityIssue(
                transaction.transaction_id,
                "longitude",
                str(transaction.longitude),
                "invalid_longitude",
                "longitude must be finite and between -180 and 180",
            )
        )
    if parse_ipv4(transaction.ip_address) is None:
        issues.append(
            QualityIssue(
                transaction.transaction_id,
                "ip_address",
                transaction.ip_address,
                "invalid_ipv4",
                "not a valid IPv4 address (each octet must be 0-255)",
            )
        )
    if not is_valid_device_id(transaction.device_id):
        issues.append(
            QualityIssue(
                transaction.transaction_id,
                "device_id",
                transaction.device_id,
                "invalid_device_id",
                "device_id must be a MAC address or UUID",
            )
        )
    return tuple(issues)


def validate_transactions(
    transactions: Sequence[Transaction],
) -> tuple[QualityIssue, ...]:
    issues: list[QualityIssue] = []
    seen_ids: set[int] = set()
    for transaction in transactions:
        issues.extend(validate_transaction(transaction))
        if transaction.transaction_id in seen_ids:
            issues.append(
                QualityIssue(
                    transaction.transaction_id,
                    "transaction_id",
                    str(transaction.transaction_id),
                    "duplicate_transaction_id",
                    "transaction_id appears more than once",
                )
            )
        seen_ids.add(transaction.transaction_id)
    return tuple(issues)


def issues_by_transaction(
    issues: Sequence[QualityIssue],
) -> dict[int | None, tuple[QualityIssue, ...]]:
    grouped: dict[int | None, list[QualityIssue]] = {}
    for issue in issues:
        grouped.setdefault(issue.transaction_id, []).append(issue)
    return {key: tuple(value) for key, value in grouped.items()}
