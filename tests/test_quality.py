from dataclasses import replace
from pathlib import Path

import pytest

from geofraud.loading import load_transactions
from geofraud.models import Transaction
from geofraud.quality import (
    is_valid_coordinate,
    is_valid_device_id,
    is_valid_latitude,
    is_valid_longitude,
    issues_by_transaction,
    parse_ipv4,
    validate_transaction,
    validate_transactions,
)


def _transaction(
    transactions: tuple[Transaction, ...], transaction_id: int
) -> Transaction:
    return next(item for item in transactions if item.transaction_id == transaction_id)


def test_flags_row_7_invalid_latitude(
    transactions: tuple[Transaction, ...],
) -> None:
    # Arrange
    transaction = _transaction(transactions, 7)

    # Act
    issues = validate_transaction(transaction)

    # Assert
    assert [(issue.field, issue.code) for issue in issues] == [
        ("latitude", "invalid_latitude")
    ]
    assert issues[0].value == "-92.253425"


def test_flags_row_9_invalid_ipv4(
    transactions: tuple[Transaction, ...],
) -> None:
    # Arrange
    transaction = _transaction(transactions, 9)

    # Act
    issues = validate_transaction(transaction)

    # Assert
    assert [(issue.field, issue.code) for issue in issues] == [
        ("ip_address", "invalid_ipv4")
    ]
    assert issues[0].value == "156.33.341.9"


def test_source_table_has_exactly_two_hard_quality_failures(
    transactions: tuple[Transaction, ...],
) -> None:
    # Act
    issues = validate_transactions(transactions)

    # Assert
    assert {(issue.transaction_id, issue.code) for issue in issues} == {
        (7, "invalid_latitude"),
        (9, "invalid_ipv4"),
    }


def test_issues_grouped_by_transaction(
    transactions: tuple[Transaction, ...],
) -> None:
    issues = validate_transactions(transactions)
    grouped = issues_by_transaction(issues)

    assert set(grouped) == {7, 9}
    assert grouped[7][0].code == "invalid_latitude"
    assert grouped[9][0].code == "invalid_ipv4"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("F4:5C:89:A3:03:A7", True),
        ("f4:5c:89:a3:03:a7", True),
        ("BE084451-3CC0-46FB-8CCE-F29D2C48B68D", True),
        ("D8:BB:2C:71:0E:5A", True),
        ("not-a-device", False),
        ("F4:5C:89:A3:03", False),
        ("BE0844513CC046FB8CCEF29D2C48B68D", False),
    ],
)
def test_device_id_format_validation(value: str, expected: bool) -> None:
    assert is_valid_device_id(value) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("156.33.242.12", "156.33.242.12"),
        ("13.32.32.0", "13.32.32.0"),
        ("156.33.341.9", None),
        ("999.1.1.1", None),
        ("not-an-ip", None),
        ("2001:db8::1", None),
    ],
)
def test_parse_ipv4(value: str, expected: str | None) -> None:
    result = parse_ipv4(value)
    assert (str(result) if result is not None else None) == expected


@pytest.mark.parametrize(
    ("latitude", "expected"),
    [(-90.0, True), (90.0, True), (0.0, True), (-90.0001, False), (91.0, False)],
)
def test_latitude_boundaries(latitude: float, expected: bool) -> None:
    assert is_valid_latitude(latitude) is expected


@pytest.mark.parametrize(
    ("longitude", "expected"),
    [(-180.0, True), (180.0, True), (-180.1, False), (181.0, False)],
)
def test_longitude_boundaries(longitude: float, expected: bool) -> None:
    assert is_valid_longitude(longitude) is expected


def test_coordinate_validity_is_conjunction() -> None:
    assert is_valid_coordinate(10.0, 106.0) is True
    assert is_valid_coordinate(-92.0, 106.0) is False
    assert is_valid_coordinate(10.0, 181.0) is False


def test_validate_transaction_flags_amount_and_longitude(
    transactions: tuple[Transaction, ...],
) -> None:
    # Arrange
    txn = replace(
        _transaction(transactions, 1),
        amount_vnd=0,
        longitude=-181.0,
    )

    # Act
    codes = {issue.code for issue in validate_transaction(txn)}

    # Assert
    assert codes == {"invalid_amount", "invalid_longitude"}


def test_duplicate_transaction_id_is_flagged(
    transactions: tuple[Transaction, ...],
) -> None:
    txn = _transaction(transactions, 1)
    issues = validate_transactions([txn, txn])
    duplicate_issues = [
        issue for issue in issues if issue.code == "duplicate_transaction_id"
    ]
    assert len(duplicate_issues) == 1
    assert duplicate_issues[0].transaction_id == 1


def test_load_transactions_rejects_missing_column(tmp_path: Path) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text(
        "transaction_id,customer,timestamp_gmt7\n1,Thao,2020-09-02 18:43\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="missing required columns"):
        load_transactions(bad)


def test_load_transactions_rejects_malformed_row(tmp_path: Path) -> None:
    bad = tmp_path / "bad_row.csv"
    bad.write_text(
        "transaction_id,customer,timestamp_gmt7,amount_vnd,vendor,latitude,"
        "longitude,ip_address,device_id\n"
        "1,Thao,not-a-date,1000,Tiki,10.0,106.0,118.69.35.205,F4:5C:89:A3:03:A7\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="bad_row.csv:2"):
        load_transactions(bad)
