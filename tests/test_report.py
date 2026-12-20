import csv
from pathlib import Path

from geofraud.queries import run_shared_devices_query
from geofraud.report import (
    build_analysis,
    build_transaction_rows,
    format_report,
    format_sql_rows,
    write_outputs,
)


def test_build_analysis_end_to_end() -> None:
    analysis = build_analysis()

    assert len(analysis.transactions) == 21
    assert len(analysis.quality_issues) == 2
    assert [item.value for item in analysis.shared_devices] == ["A8:20:66:58:8D:41"]
    assert [item.value for item in analysis.shared_ips] == ["173.166.164.121"]
    assert len(analysis.card_testing) == 1
    assert [item.rule for item in analysis.metrics] == ["A", "B"]
    assert analysis.sql_rows[0]["device_id"] == "A8:20:66:58:8D:41"


def test_transaction_evidence_rows_capture_lan_case() -> None:
    analysis = build_analysis()
    rows = {row["transaction_id"]: row for row in build_transaction_rows(analysis)}

    row_20 = rows[20]
    assert row_20["gps_local_time"] == "2020-09-19 09:50 EDT"
    assert row_20["rule_a_ip_gps"] == "clear"
    assert row_20["rule_b_day_baseline"] == "flag"
    assert row_20["cross_account_device"] == "yes"
    assert row_20["cross_account_device_customers"] == "Lan, Thao"
    assert row_20["card_testing_burst"] == "yes"
    assert row_20["ip_country"] == "US"
    assert row_20["gps_country"] == "US"

    row_9 = rows[9]
    assert row_9["quality_issues"] == "invalid_ipv4"
    assert row_9["rule_a_ip_gps"] == "not_evaluable"
    assert row_9["exceeds_900kmh"] == "flag"
    assert row_9["speed_kmh"] == "1091.34"

    row_3 = rows[3]
    assert row_3["quality_issues"] == ""
    assert row_3["rule_a_ip_gps"] == "flag"
    assert row_3["exceeds_900kmh"] == "flag"


def test_report_mentions_all_sections() -> None:
    text = format_report(build_analysis())

    for heading in (
        "DATA-QUALITY FAILURES",
        "TRAVEL FROM EACH CUSTOMER",
        "RULE A - IP COUNTRY VS GPS COUNTRY",
        "SHARED DEVICES ACROSS CUSTOMERS",
        "SHARED IPs ACROSS CUSTOMERS",
        "CARD-TESTING BURST",
        "RULE B",
        "PART 2 - RULE METRICS",
        "CROSS-ACCOUNT DEVICE REUSE",
    ):
        assert heading in text
    assert "A8:20:66:58:8D:41" in text
    assert "173.166.164.121" in text
    rule_a_line = next(line for line in text.splitlines() if "# 3 IP=" in line)
    assert "flag" in rule_a_line
    assert "[anycast: country database-dependent; do not rely]" in rule_a_line


def test_sql_output_matches_python_shared_devices() -> None:
    analysis = build_analysis()
    sql_rows = analysis.sql_rows

    assert len(sql_rows) == 1
    row = sql_rows[0]
    assert row["device_id"] == "A8:20:66:58:8D:41"
    assert row["customer_count"] == 2
    assert set(str(row["customers"]).split(",")) == {"Thao", "Lan"}
    assert row["transaction_count"] == 6
    assert row["transaction_ids"] == "2,8,17,18,19,20"
    assert format_sql_rows(analysis).startswith("SQLite: devices used")


def test_sql_runner_accepts_custom_query(tmp_path: Path) -> None:
    query = tmp_path / "query.sql"
    query.write_text(
        "SELECT customer, COUNT(*) AS n FROM transactions GROUP BY customer "
        "ORDER BY customer",
        encoding="utf-8",
    )
    rows = run_shared_devices_query(build_analysis().transactions, query)
    assert rows == (
        {"customer": "Lan", "n": 6},
        {"customer": "Minh", "n": 5},
        {"customer": "Thao", "n": 10},
    )


def test_write_outputs_creates_expected_csvs(tmp_path: Path) -> None:
    analysis = build_analysis()
    written = write_outputs(analysis, tmp_path)
    names = {path.name for path in written}

    assert names == {
        "part1_transaction_evidence.csv",
        "part1_quality_issues.csv",
        "part1_shared_devices.csv",
        "part1_shared_ips.csv",
        "part1_card_testing.csv",
        "part2_rule_metrics.csv",
        "sql_shared_devices.csv",
    }
    for path in written:
        assert path.exists()
        assert path.stat().st_size > 0
    with (tmp_path / "part1_transaction_evidence.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 21
    assert rows[19]["card_testing_burst"] == "yes"
