from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from geofraud.geo import (
    PLAUSIBLE_SPEED_KMH,
    haversine_km,
    local_time,
    travel_metrics,
)
from geofraud.models import Transaction


def test_haversine_one_degree_of_longitude_at_equator() -> None:
    distance = haversine_km(0.0, 0.0, 0.0, 1.0)
    assert distance == pytest.approx(111.195, abs=0.2)


def test_haversine_rejects_invalid_coordinate() -> None:
    with pytest.raises(ValueError, match="Invalid second coordinate"):
        haversine_km(0.0, 0.0, -92.0, 0.0)


def test_travel_metrics_for_source_rows(
    transactions: tuple[Transaction, ...],
) -> None:
    metrics = {item.transaction_id: item for item in travel_metrics(transactions)}

    assert metrics[1].status == "no_previous"
    assert metrics[2].status == "ok"
    assert metrics[2].distance_km == pytest.approx(1119.18, abs=0.05)
    assert metrics[2].speed_kmh == pytest.approx(15.13, abs=0.05)
    assert metrics[3].speed_kmh == pytest.approx(1524.13, abs=0.1)
    assert metrics[7].status == "invalid_current_coordinates"
    assert metrics[8].status == "invalid_previous_coordinates"
    assert metrics[8].distance_km is None
    assert metrics[9].speed_kmh == pytest.approx(1091.34, abs=0.1)
    assert metrics[18].speed_kmh == 0.0
    assert metrics[21].speed_kmh == pytest.approx(1168.89, abs=0.1)


def test_implausible_speed_flags_three_rows(
    transactions: tuple[Transaction, ...],
) -> None:
    metrics = travel_metrics(transactions, threshold_kmh=PLAUSIBLE_SPEED_KMH)
    flagged = {
        item.transaction_id for item in metrics if item.exceeds_plausible_speed is True
    }

    assert flagged == {3, 9, 21}


def test_threshold_sensitivity_shows_borderline_flags(
    transactions: tuple[Transaction, ...],
) -> None:
    metrics = travel_metrics(transactions, threshold_kmh=1200.0)
    flagged = {
        item.transaction_id for item in metrics if item.exceeds_plausible_speed is True
    }

    assert flagged == {3}


def test_lan_20_is_0950_in_washington_not_2050(
    transactions: tuple[Transaction, ...],
) -> None:
    txn = next(item for item in transactions if item.transaction_id == 20)
    washington = local_time(txn.timestamp_gmt7, "America/New_York")

    assert washington.strftime("%Y-%m-%d %H:%M") == "2020-09-19 09:50"
    assert washington.utcoffset() == timedelta(hours=-4)
    assert washington.hour == 9
    assert washington.minute == 50


def test_local_time_rejects_naive_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        local_time(datetime(2020, 9, 19, 20, 50), "America/New_York")


def test_local_time_rejects_unknown_timezone() -> None:
    with pytest.raises(ValueError, match="Unknown IANA timezone"):
        local_time(
            datetime(2020, 9, 19, 20, 50, tzinfo=UTC),
            "Not/AZone",
        )


def test_travel_metrics_handles_unsorted_input(
    transactions: tuple[Transaction, ...],
) -> None:
    shuffled = tuple(reversed(transactions))
    metrics = {item.transaction_id: item for item in travel_metrics(shuffled)}
    assert metrics[3].previous_transaction_id == 2
    assert metrics[21].previous_transaction_id == 20


def test_non_positive_time_is_not_given_a_speed() -> None:
    txn = Transaction(
        transaction_id=1,
        customer="A",
        timestamp_gmt7=datetime(2020, 9, 1, 10, 0, tzinfo=UTC),
        amount_vnd=1000,
        vendor="V",
        latitude=10.0,
        longitude=106.0,
        ip_address="118.69.35.205",
        device_id="F4:5C:89:A3:03:A7",
    )
    duplicate_time = replace(txn, transaction_id=2, latitude=11.0)
    metrics = travel_metrics([txn, duplicate_time])
    assert metrics[1].status == "non_positive_time"
    assert metrics[1].speed_kmh is None
