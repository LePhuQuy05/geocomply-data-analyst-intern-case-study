"""Immutable data structures used across the analysis."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Transaction:
    """A single transaction, with its timestamp stored in Vietnam time (GMT+7)."""

    transaction_id: int
    customer: str
    timestamp_gmt7: datetime
    amount_vnd: int
    vendor: str
    latitude: float
    longitude: float
    ip_address: str
    device_id: str


@dataclass(frozen=True)
class Customer:
    customer: str
    home: str
    usual_device: str
    what_we_know: str


@dataclass(frozen=True)
class RuleDefinition:
    rule: str
    logic: str
    flagged_per_day: int
    confirmed_fraud_among_flagged: int


@dataclass(frozen=True)
class QualityIssue:
    transaction_id: int | None
    field: str
    value: str
    code: str
    message: str


@dataclass(frozen=True)
class IpIntel:
    ip_address: str
    is_valid: bool
    country_code: str | None
    country_name: str | None
    city: str | None
    asn: str | None
    org: str | None
    source: str
    checked_at: str
    notes: str


@dataclass(frozen=True)
class LocationReference:
    latitude: float
    longitude: float
    country_code: str | None
    city: str | None
    timezone: str | None
    location_type: str
    source: str
    notes: str


@dataclass(frozen=True)
class TravelMetrics:
    transaction_id: int
    previous_transaction_id: int | None
    distance_km: float | None
    elapsed_hours: float | None
    speed_kmh: float | None
    status: str
    exceeds_plausible_speed: bool | None
