"""Distance, implied-speed and local-time calculations (all deterministic)."""

import math
from collections.abc import Sequence
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from geofraud.models import Transaction, TravelMetrics
from geofraud.quality import is_valid_coordinate

EARTH_RADIUS_KM = 6371.0088
PLAUSIBLE_SPEED_KMH = 900.0


def coordinate_key(latitude: float, longitude: float) -> tuple[float, float]:
    """Normalize coordinates for joining against the reference snapshot."""

    return (round(latitude, 6), round(longitude, 6))


def haversine_km(
    latitude_1: float, longitude_1: float, latitude_2: float, longitude_2: float
) -> float:
    """Great-circle distance in kilometres between two valid coordinates."""

    if not is_valid_coordinate(latitude_1, longitude_1):
        raise ValueError(f"Invalid first coordinate: ({latitude_1}, {longitude_1})")
    if not is_valid_coordinate(latitude_2, longitude_2):
        raise ValueError(f"Invalid second coordinate: ({latitude_2}, {longitude_2})")
    phi_1 = math.radians(latitude_1)
    phi_2 = math.radians(latitude_2)
    delta_phi = math.radians(latitude_2 - latitude_1)
    delta_lambda = math.radians(longitude_2 - longitude_1)
    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi_1) * math.cos(phi_2) * math.sin(delta_lambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def _travel_record(
    current: Transaction,
    previous: Transaction | None,
    threshold_kmh: float,
) -> TravelMetrics:
    if previous is None:
        return TravelMetrics(
            current.transaction_id, None, None, None, None, "no_previous", None
        )
    if not is_valid_coordinate(current.latitude, current.longitude):
        return TravelMetrics(
            current.transaction_id,
            previous.transaction_id,
            None,
            None,
            None,
            "invalid_current_coordinates",
            None,
        )
    if not is_valid_coordinate(previous.latitude, previous.longitude):
        return TravelMetrics(
            current.transaction_id,
            previous.transaction_id,
            None,
            None,
            None,
            "invalid_previous_coordinates",
            None,
        )
    elapsed_hours = (
        current.timestamp_gmt7 - previous.timestamp_gmt7
    ).total_seconds() / 3600.0
    if elapsed_hours <= 0:
        return TravelMetrics(
            current.transaction_id,
            previous.transaction_id,
            None,
            elapsed_hours,
            None,
            "non_positive_time",
            None,
        )
    distance_km = haversine_km(
        previous.latitude,
        previous.longitude,
        current.latitude,
        current.longitude,
    )
    speed_kmh = distance_km / elapsed_hours
    return TravelMetrics(
        transaction_id=current.transaction_id,
        previous_transaction_id=previous.transaction_id,
        distance_km=round(distance_km, 2),
        elapsed_hours=round(elapsed_hours, 3),
        speed_kmh=round(speed_kmh, 2),
        status="ok",
        exceeds_plausible_speed=speed_kmh > threshold_kmh,
    )


def travel_metrics(
    transactions: Sequence[Transaction],
    threshold_kmh: float = PLAUSIBLE_SPEED_KMH,
) -> tuple[TravelMetrics, ...]:
    """Compute distance/speed from each customer's previous transaction."""

    ordered = sorted(
        transactions, key=lambda item: (item.timestamp_gmt7, item.transaction_id)
    )
    previous_by_customer: dict[str, Transaction] = {}
    results: list[TravelMetrics] = []
    for transaction in ordered:
        previous = previous_by_customer.get(transaction.customer)
        results.append(_travel_record(transaction, previous, threshold_kmh))
        previous_by_customer[transaction.customer] = transaction
    return tuple(results)


def local_time(timestamp: datetime, timezone_name: str) -> datetime:
    """Convert an aware timestamp to the named IANA timezone (DST-aware)."""

    if timestamp.tzinfo is None:
        raise ValueError("timestamp must be timezone-aware")
    try:
        zone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown IANA timezone: {timezone_name}") from exc
    return timestamp.astimezone(zone)
