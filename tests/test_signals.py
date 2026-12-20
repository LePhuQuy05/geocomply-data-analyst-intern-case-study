import pytest

from geofraud.loading import (
    load_transactions,
)
from geofraud.models import IpIntel, LocationReference, Transaction
from geofraud.signals import (
    card_testing_alerts,
    card_testing_flags,
    cross_account_device_flags,
    rule_a_results,
    rule_b_results,
    shared_devices,
    shared_ips,
)


def test_rule_a_results_match_country_mismatch(
    transactions: tuple[Transaction, ...],
    ip_intel: tuple[IpIntel, ...],
    locations: tuple[LocationReference, ...],
) -> None:
    results = {
        item.transaction_id: item
        for item in rule_a_results(transactions, ip_intel, locations)
    }
    flagged = {
        transaction_id
        for transaction_id, item in results.items()
        if item.flagged is True
    }
    not_evaluable = {
        transaction_id
        for transaction_id, item in results.items()
        if item.flagged is None
    }

    assert flagged == {2, 3, 4, 10, 13, 15}
    assert not_evaluable == {6, 7, 9}
    assert results[20].flagged is False
    assert results[5].flagged is False


def test_rule_b_day_baseline_flags_only_lan_20(
    transactions: tuple[Transaction, ...],
) -> None:
    results = {
        item.transaction_id: item
        for item in rule_b_results(transactions, baseline="day")
    }
    flagged = {
        transaction_id for transaction_id, item in results.items() if item.flagged
    }

    assert flagged == {20}
    assert results[20].is_new_device is True
    assert results[20].is_first_vendor is True
    assert results[20].average_prior_amount == pytest.approx(85_000.0)
    assert results[20].amount_multiple == pytest.approx(56.4706, abs=0.001)


def test_rule_b_strict_baseline_misses_20_due_to_warmed_device(
    transactions: tuple[Transaction, ...],
) -> None:
    results = {
        item.transaction_id: item
        for item in rule_b_results(transactions, baseline="transaction")
    }

    assert not any(item.flagged for item in results.values())
    assert results[20].is_new_device is False
    assert results[20].average_prior_amount == pytest.approx(31_250.0)
    assert results[20].amount_multiple == pytest.approx(153.6)


def test_rule_b_thao_threshold_is_missed(
    transactions: tuple[Transaction, ...],
) -> None:
    results = {
        item.transaction_id: item
        for item in rule_b_results(transactions, baseline="day")
    }
    # Row 2 is a new device and first Apple purchase, but 2M is not > 3 x 1M.
    assert results[2].is_new_device is True
    assert results[2].is_first_vendor is True
    assert results[2].amount_multiple == pytest.approx(2.0)
    assert results[2].flagged is False


def test_shared_devices_returns_a8_cluster(
    transactions: tuple[Transaction, ...],
) -> None:
    devices = shared_devices(transactions)

    assert len(devices) == 1
    cluster = devices[0]
    assert cluster.value == "A8:20:66:58:8D:41"
    assert cluster.customers == ("Lan", "Thao")
    assert cluster.transaction_ids == (2, 8, 17, 18, 19, 20)
    assert cluster.customer_count == 2
    assert cluster.transaction_count == 6


def test_cross_account_device_signal_flags_all_a8_rows(
    transactions: tuple[Transaction, ...],
) -> None:
    assert cross_account_device_flags(transactions) == frozenset({2, 8, 17, 18, 19, 20})


def test_shared_ips_returns_the_weak_link(
    transactions: tuple[Transaction, ...],
) -> None:
    ips = shared_ips(transactions)

    assert len(ips) == 1
    link = ips[0]
    assert link.value == "173.166.164.121"
    assert link.customers == ("Minh", "Thao")
    assert link.transaction_ids == (4, 15)


def test_shared_attribute_requires_at_least_two_customers(
    transactions: tuple[Transaction, ...],
) -> None:
    with pytest.raises(ValueError, match="at least 2"):
        shared_devices(transactions, min_customers=1)


def test_shared_attribute_ignores_blank_values() -> None:
    from geofraud.signals import shared_attribute

    txn = Transaction(
        transaction_id=1,
        customer="A",
        timestamp_gmt7=load_transactions()[0].timestamp_gmt7,
        amount_vnd=1000,
        vendor="V",
        latitude=10.0,
        longitude=106.0,
        ip_address="118.69.35.205",
        device_id="",
    )
    assert shared_attribute([txn], lambda item: item.device_id) == ()


def test_card_testing_detects_lan_burst(
    transactions: tuple[Transaction, ...],
) -> None:
    alerts = card_testing_alerts(transactions)

    assert len(alerts) == 1
    alert = alerts[0]
    assert alert.customer == "Lan"
    assert alert.device_id == "A8:20:66:58:8D:41"
    assert alert.small_transaction_ids == (17, 18, 19)
    assert alert.big_transaction_id == 20
    assert card_testing_flags(transactions) == frozenset({17, 18, 19, 20})


def test_card_testing_ignores_small_purchase_after_big_one(
    transactions: tuple[Transaction, ...],
) -> None:
    # Row 21 is small but comes after row 20; it must not be folded into the burst.
    assert 21 not in card_testing_flags(transactions)


def test_card_testing_requires_big_transaction(
    transactions: tuple[Transaction, ...],
) -> None:
    # Remove the big Apple transaction: the three Steam micro-purchases alone
    # must not produce an alert.
    without_big = tuple(item for item in transactions if item.transaction_id != 20)
    assert card_testing_alerts(without_big) == ()


def test_rule_b_rejects_unknown_baseline(
    transactions: tuple[Transaction, ...],
) -> None:
    with pytest.raises(ValueError, match="baseline"):
        rule_b_results(transactions, baseline="unknown")  # type: ignore[arg-type]


def test_card_testing_window_is_configurable(
    transactions: tuple[Transaction, ...],
) -> None:
    assert card_testing_alerts(transactions, window_minutes=10) == ()
