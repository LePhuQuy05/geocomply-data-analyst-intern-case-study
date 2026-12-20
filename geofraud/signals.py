"""Case-specific signals built from the source tables and reference snapshots."""

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from geofraud.geo import coordinate_key
from geofraud.models import (
    IpIntel,
    LocationReference,
    Transaction,
)
from geofraud.quality import is_valid_coordinate, parse_ipv4


@dataclass(frozen=True)
class RuleAResult:
    transaction_id: int
    ip_country: str | None
    gps_country: str | None
    flagged: bool | None
    reason: str


@dataclass(frozen=True)
class RuleBResult:
    transaction_id: int
    flagged: bool
    is_new_device: bool
    is_first_vendor: bool
    average_prior_amount: float | None
    amount_multiple: float | None
    reason: str


@dataclass(frozen=True)
class SharedAttribute:
    value: str
    customers: tuple[str, ...]
    transaction_ids: tuple[int, ...]

    @property
    def customer_count(self) -> int:
        return len(self.customers)

    @property
    def transaction_count(self) -> int:
        return len(self.transaction_ids)


@dataclass(frozen=True)
class CardTestingAlert:
    customer: str
    device_id: str
    small_transaction_ids: tuple[int, ...]
    big_transaction_id: int
    window_minutes: int


def build_ip_index(entries: Sequence[IpIntel]) -> dict[str, IpIntel]:
    return {entry.ip_address: entry for entry in entries}


def build_location_index(
    entries: Sequence[LocationReference],
) -> dict[tuple[float, float], LocationReference]:
    return {coordinate_key(entry.latitude, entry.longitude): entry for entry in entries}


def gps_country(
    transaction: Transaction,
    locations: dict[tuple[float, float], LocationReference],
) -> str | None:
    if not is_valid_coordinate(transaction.latitude, transaction.longitude):
        return None
    location = locations.get(
        coordinate_key(transaction.latitude, transaction.longitude)
    )
    return location.country_code if location else None


ANYCAST_CAVEAT = " [anycast: country database-dependent; do not rely]"


def _anycast_caveat(ip_entry: IpIntel | None) -> str:
    """Return the caveat for anycast IPs; the flag itself stays a literal comparison."""

    if ip_entry is not None and "anycast" in ip_entry.notes.lower():
        return ANYCAST_CAVEAT
    return ""


def rule_a_results(
    transactions: Sequence[Transaction],
    ip_intel: Sequence[IpIntel],
    locations: Sequence[LocationReference],
) -> tuple[RuleAResult, ...]:
    """Rule A: IP country differs from GPS country; None means not evaluable.

    The comparison is never special-cased: an anycast IP keeps its literal
    snapshot result, and the reason carries a data-driven caveat because the
    country can vary by database.
    """

    ip_index = build_ip_index(ip_intel)
    location_index = build_location_index(locations)
    results: list[RuleAResult] = []
    for transaction in transactions:
        ip_entry = ip_index.get(transaction.ip_address)
        caveat = _anycast_caveat(ip_entry)
        ip_country = (
            ip_entry.country_code
            if ip_entry is not None and ip_entry.is_valid
            else None
        )
        gps = gps_country(transaction, location_index)
        if parse_ipv4(transaction.ip_address) is None or ip_country is None:
            results.append(
                RuleAResult(
                    transaction.transaction_id,
                    None,
                    gps,
                    None,
                    "not evaluable: IP invalid or missing from reference snapshot"
                    + caveat,
                )
            )
            continue
        if gps is None:
            results.append(
                RuleAResult(
                    transaction.transaction_id,
                    ip_country,
                    None,
                    None,
                    "not evaluable: GPS coordinates are invalid or over water" + caveat,
                )
            )
            continue
        flagged = ip_country != gps
        reason = (
            f"IP country {ip_country} differs from GPS country {gps}"
            if flagged
            else f"IP country {ip_country} matches GPS country {gps}"
        )
        results.append(
            RuleAResult(
                transaction.transaction_id,
                ip_country,
                gps,
                flagged,
                reason + caveat,
            )
        )
    return tuple(results)


def _baseline_for(
    transaction: Transaction,
    customer_transactions: Sequence[Transaction],
    baseline: Literal["day", "transaction"],
) -> tuple[Transaction, ...]:
    if baseline == "day":
        transaction_day = transaction.timestamp_gmt7.date()
        return tuple(
            item
            for item in customer_transactions
            if item.timestamp_gmt7.date() < transaction_day
        )
    return tuple(
        item
        for item in customer_transactions
        if (item.timestamp_gmt7, item.transaction_id)
        < (transaction.timestamp_gmt7, transaction.transaction_id)
    )


def rule_b_results(
    transactions: Sequence[Transaction],
    baseline: Literal["day", "transaction"] = "day",
) -> tuple[RuleBResult, ...]:
    """Rule B: new device + first vendor + amount > 3x prior average.

    The default baseline uses the customer's history before the current calendar
    day (a daily batch rule). ``baseline="transaction"`` is the stricter
    point-in-time variant, used to show sensitivity to the "new device"
    definition; see README/write-up.
    """

    if baseline not in ("day", "transaction"):
        raise ValueError("baseline must be 'day' or 'transaction'")
    ordered = sorted(
        transactions, key=lambda item: (item.timestamp_gmt7, item.transaction_id)
    )
    by_customer: dict[str, list[Transaction]] = defaultdict(list)
    results: list[RuleBResult] = []
    for transaction in ordered:
        customer_history = by_customer[transaction.customer]
        prior = _baseline_for(transaction, customer_history, baseline)
        prior_devices = {item.device_id for item in prior}
        prior_vendors = {item.vendor for item in prior}
        is_new_device = transaction.device_id not in prior_devices
        is_first_vendor = transaction.vendor not in prior_vendors
        if prior:
            average = sum(item.amount_vnd for item in prior) / len(prior)
            multiple = transaction.amount_vnd / average
            flagged = (
                is_new_device
                and is_first_vendor
                and transaction.amount_vnd > 3.0 * average
            )
            reason = (
                f"new_device={is_new_device}, first_vendor={is_first_vendor}, "
                f"multiple_of_prior_average={multiple:.2f}"
            )
        else:
            average = None
            multiple = None
            flagged = False
            reason = "no prior history to compute an average"
        results.append(
            RuleBResult(
                transaction.transaction_id,
                flagged,
                is_new_device,
                is_first_vendor,
                average,
                multiple,
                reason,
            )
        )
        customer_history.append(transaction)
    return tuple(results)


def shared_attribute(
    transactions: Sequence[Transaction],
    selector: Callable[[Transaction], str],
    min_customers: int = 2,
) -> tuple[SharedAttribute, ...]:
    """Return values (device IDs, IPs) observed on at least ``min_customers``."""

    if min_customers < 2:
        raise ValueError("min_customers must be at least 2")
    customers_by_value: dict[str, set[str]] = defaultdict(set)
    ids_by_value: dict[str, list[int]] = defaultdict(list)
    for transaction in transactions:
        value = selector(transaction)
        if not value:
            continue
        customers_by_value[value].add(transaction.customer)
        ids_by_value[value].append(transaction.transaction_id)
    shared = [
        SharedAttribute(
            value=value,
            customers=tuple(sorted(customers)),
            transaction_ids=tuple(sorted(ids_by_value[value])),
        )
        for value, customers in customers_by_value.items()
        if len(customers) >= min_customers
    ]
    return tuple(
        sorted(
            shared,
            key=lambda item: (
                -item.customer_count,
                -item.transaction_count,
                item.value,
            ),
        )
    )


def shared_devices(
    transactions: Sequence[Transaction], min_customers: int = 2
) -> tuple[SharedAttribute, ...]:
    return shared_attribute(transactions, lambda item: item.device_id, min_customers)


def cross_account_device_flags(
    transactions: Sequence[Transaction], min_customers: int = 2
) -> frozenset[int]:
    """New signal: flag transactions on a device seen on >= 2 customers."""

    flagged: set[int] = set()
    for cluster in shared_devices(transactions, min_customers=min_customers):
        flagged.update(cluster.transaction_ids)
    return frozenset(flagged)


def shared_ips(
    transactions: Sequence[Transaction], min_customers: int = 2
) -> tuple[SharedAttribute, ...]:
    return shared_attribute(transactions, lambda item: item.ip_address, min_customers)


def card_testing_alerts(
    transactions: Sequence[Transaction],
    window_minutes: int = 30,
    small_amount_vnd: int = 100_000,
    big_amount_vnd: int = 1_000_000,
    min_small_transactions: int = 3,
) -> tuple[CardTestingAlert, ...]:
    """Detect a burst of small purchases followed by a large one on one device."""

    if min_small_transactions < 1:
        raise ValueError("min_small_transactions must be positive")
    if window_minutes <= 0:
        raise ValueError("window_minutes must be positive")
    window = timedelta(minutes=window_minutes)
    grouped: dict[tuple[str, str], list[Transaction]] = defaultdict(list)
    for transaction in transactions:
        grouped[(transaction.customer, transaction.device_id)].append(transaction)
    alerts: list[CardTestingAlert] = []
    for (customer, device_id), group in grouped.items():
        ordered = sorted(
            group, key=lambda item: (item.timestamp_gmt7, item.transaction_id)
        )
        for index, candidate in enumerate(ordered):
            if candidate.amount_vnd < big_amount_vnd:
                continue
            small = tuple(
                item
                for item in ordered[:index]
                if candidate.timestamp_gmt7 - window
                <= item.timestamp_gmt7
                < candidate.timestamp_gmt7
                and item.amount_vnd <= small_amount_vnd
            )
            if len(small) >= min_small_transactions:
                alerts.append(
                    CardTestingAlert(
                        customer=customer,
                        device_id=device_id,
                        small_transaction_ids=tuple(
                            item.transaction_id for item in small
                        ),
                        big_transaction_id=candidate.transaction_id,
                        window_minutes=window_minutes,
                    )
                )
    return tuple(sorted(alerts, key=lambda item: item.big_transaction_id))


def card_testing_flags(
    transactions: Sequence[Transaction],
    window_minutes: int = 30,
    small_amount_vnd: int = 100_000,
    big_amount_vnd: int = 1_000_000,
    min_small_transactions: int = 3,
) -> frozenset[int]:
    alerts = card_testing_alerts(
        transactions,
        window_minutes=window_minutes,
        small_amount_vnd=small_amount_vnd,
        big_amount_vnd=big_amount_vnd,
        min_small_transactions=min_small_transactions,
    )
    flagged: set[int] = set()
    for alert in alerts:
        flagged.update(alert.small_transaction_ids)
        flagged.add(alert.big_transaction_id)
    return frozenset(flagged)
