"""Assemble the case analysis and render human-readable / CSV outputs."""

import csv
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from geofraud.geo import local_time, travel_metrics
from geofraud.loading import (
    DATA_DIR,
    load_customers,
    load_ip_intel,
    load_location_reference,
    load_rules,
    load_transactions,
)
from geofraud.metrics import (
    REVIEW_CAPACITY_PER_DAY,
    TOTAL_FRAUD_PER_DAY,
    TOTAL_TRANSACTIONS_PER_DAY,
    RuleMetrics,
    evaluate_rules,
)
from geofraud.models import (
    Customer,
    IpIntel,
    LocationReference,
    QualityIssue,
    RuleDefinition,
    Transaction,
    TravelMetrics,
)
from geofraud.quality import issues_by_transaction, validate_transactions
from geofraud.queries import run_shared_devices_query
from geofraud.signals import (
    CardTestingAlert,
    RuleAResult,
    RuleBResult,
    SharedAttribute,
    build_ip_index,
    build_location_index,
    card_testing_alerts,
    card_testing_flags,
    gps_country,
    rule_a_results,
    rule_b_results,
    shared_devices,
    shared_ips,
)


@dataclass(frozen=True)
class Analysis:
    transactions: tuple[Transaction, ...]
    customers: tuple[Customer, ...]
    rules: tuple[RuleDefinition, ...]
    source_label: str
    ip_intel: tuple[IpIntel, ...]
    locations: tuple[LocationReference, ...]
    quality_issues: tuple[QualityIssue, ...]
    travel: tuple[TravelMetrics, ...]
    rule_a: tuple[RuleAResult, ...]
    rule_b_day: tuple[RuleBResult, ...]
    rule_b_transaction: tuple[RuleBResult, ...]
    shared_devices: tuple[SharedAttribute, ...]
    shared_ips: tuple[SharedAttribute, ...]
    card_testing: tuple[CardTestingAlert, ...]
    metrics: tuple[RuleMetrics, ...]
    sql_rows: tuple[dict[str, object], ...]


def _data_path(data_dir: Path | None, filename: str) -> Path:
    base = DATA_DIR if data_dir is None else Path(data_dir)
    return base / filename


def build_analysis(data_dir: Path | None = None) -> Analysis:
    source_label = (
        "data/" if data_dir is None else f"{Path(data_dir).as_posix().rstrip('/')}/"
    )
    transactions = load_transactions(_data_path(data_dir, "transactions.csv"))
    customers = load_customers(_data_path(data_dir, "customers.csv"))
    rules = load_rules(_data_path(data_dir, "rules.csv"))
    ip_intel = load_ip_intel(_data_path(data_dir, "ip_intel.csv"))
    locations = load_location_reference(_data_path(data_dir, "location_reference.csv"))
    return Analysis(
        transactions=transactions,
        customers=customers,
        rules=rules,
        source_label=source_label,
        ip_intel=ip_intel,
        locations=locations,
        quality_issues=validate_transactions(transactions),
        travel=travel_metrics(transactions),
        rule_a=rule_a_results(transactions, ip_intel, locations),
        rule_b_day=rule_b_results(transactions, baseline="day"),
        rule_b_transaction=rule_b_results(transactions, baseline="transaction"),
        shared_devices=shared_devices(transactions),
        shared_ips=shared_ips(transactions),
        card_testing=card_testing_alerts(transactions),
        metrics=evaluate_rules(
            rules,
            total_transactions=TOTAL_TRANSACTIONS_PER_DAY,
            total_fraud=TOTAL_FRAUD_PER_DAY,
            review_capacity=REVIEW_CAPACITY_PER_DAY,
        ),
        sql_rows=run_shared_devices_query(transactions),
    )


def _flag(value: bool | None) -> str:
    if value is None:
        return "not_evaluable"
    return "flag" if value else "clear"


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"


def _blank(value: object | None) -> str:
    return "" if value is None else str(value)


def _number(value: float | int | None, format_spec: str) -> str:
    return "-" if value is None else format(value, format_spec)


def build_transaction_rows(
    analysis: Analysis,
) -> tuple[dict[str, object], ...]:
    """One row per transaction, joining quality, geography, rules and signals."""

    ip_index = build_ip_index(analysis.ip_intel)
    location_index = build_location_index(analysis.locations)
    quality = issues_by_transaction(analysis.quality_issues)
    travel_by_id = {item.transaction_id: item for item in analysis.travel}
    rule_a_by_id = {item.transaction_id: item for item in analysis.rule_a}
    rule_b_day_by_id = {item.transaction_id: item for item in analysis.rule_b_day}
    rule_b_strict_by_id = {
        item.transaction_id: item for item in analysis.rule_b_transaction
    }
    shared_device_by_id: dict[int, SharedAttribute] = {}
    for item in analysis.shared_devices:
        for transaction_id in item.transaction_ids:
            shared_device_by_id[transaction_id] = item
    shared_ip_by_id: dict[int, SharedAttribute] = {}
    for item in analysis.shared_ips:
        for transaction_id in item.transaction_ids:
            shared_ip_by_id[transaction_id] = item
    card_testing = card_testing_flags(analysis.transactions)
    rows: list[dict[str, object]] = []
    for transaction in sorted(
        analysis.transactions, key=lambda item: item.transaction_id
    ):
        transaction_id = transaction.transaction_id
        ip_entry = ip_index.get(transaction.ip_address)
        ip_country = (
            ip_entry.country_code
            if ip_entry is not None and ip_entry.is_valid
            else None
        )
        location = location_index.get(
            (round(transaction.latitude, 6), round(transaction.longitude, 6))
        )
        gps_country_value = gps_country(transaction, location_index)
        gps_local = ""
        if location is not None and location.timezone:
            try:
                gps_local = local_time(
                    transaction.timestamp_gmt7, location.timezone
                ).strftime("%Y-%m-%d %H:%M %Z")
            except ValueError:
                gps_local = ""
        travel = travel_by_id.get(transaction_id)
        rule_a = rule_a_by_id.get(transaction_id)
        rule_b = rule_b_day_by_id.get(transaction_id)
        rule_b_strict = rule_b_strict_by_id.get(transaction_id)
        shared_device = shared_device_by_id.get(transaction_id)
        shared_ip = shared_ip_by_id.get(transaction_id)
        rows.append(
            {
                "transaction_id": transaction_id,
                "customer": transaction.customer,
                "timestamp_gmt7": transaction.timestamp_gmt7.strftime("%Y-%m-%d %H:%M"),
                "gps_local_time": gps_local,
                "amount_vnd": transaction.amount_vnd,
                "vendor": transaction.vendor,
                "latitude": transaction.latitude,
                "longitude": transaction.longitude,
                "gps_country": _blank(gps_country_value),
                "gps_city": _blank(location.city if location else None),
                "gps_timezone": _blank(location.timezone if location else None),
                "ip_address": transaction.ip_address,
                "ip_country": _blank(ip_country),
                "ip_org": _blank(ip_entry.org if ip_entry else None),
                "device_id": transaction.device_id,
                "quality_issues": ";".join(
                    item.code for item in quality.get(transaction_id, ())
                ),
                "rule_a_ip_gps": _flag(rule_a.flagged if rule_a else None),
                "rule_b_day_baseline": _flag(rule_b.flagged if rule_b else None),
                "rule_b_transaction_baseline": _flag(
                    rule_b_strict.flagged if rule_b_strict else None
                ),
                "cross_account_device": "yes" if shared_device else "no",
                "cross_account_device_customers": _blank(
                    ", ".join(shared_device.customers) if shared_device else None
                ),
                "shared_ip_cross_customer": "yes" if shared_ip else "no",
                "shared_ip_customers": _blank(
                    ", ".join(shared_ip.customers) if shared_ip else None
                ),
                "card_testing_burst": "yes" if transaction_id in card_testing else "no",
                "previous_transaction_id": _blank(
                    travel.previous_transaction_id if travel else None
                ),
                "distance_km": _blank(travel.distance_km if travel else None),
                "elapsed_hours": _blank(travel.elapsed_hours if travel else None),
                "speed_kmh": _blank(travel.speed_kmh if travel else None),
                "travel_status": _blank(travel.status if travel else None),
                "exceeds_900kmh": _flag(
                    travel.exceeds_plausible_speed if travel else None
                ),
            }
        )
    return tuple(rows)


def _metric_rows(metrics: Sequence[RuleMetrics]) -> list[dict[str, object]]:
    return [
        {
            "rule": item.rule,
            "logic": item.logic,
            "flagged_per_day": item.flagged_per_day,
            "true_positives": item.true_positives,
            "false_positives": item.false_positives,
            "false_negatives": item.false_negatives,
            "precision": round(item.precision, 4),
            "recall": round(item.recall, 4),
            "f1": round(item.f1, 4),
            "flag_rate": round(item.flag_rate, 6),
            "false_positive_rate": round(item.false_positive_rate, 6),
            "capacity_feasible": item.capacity_feasible,
            "review_days_needed": round(item.review_days_needed, 2),
            "reviewable_fraction": round(item.reviewable_fraction, 4),
            "expected_fraud_caught_random_review": round(
                item.expected_fraud_caught_under_random_review, 2
            ),
            "capacity_constrained_recall": round(item.capacity_constrained_recall, 4),
        }
        for item in metrics
    ]


def _write_csv(path: Path, rows: Sequence[dict[str, object]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_outputs(analysis: Analysis, output_dir: Path) -> tuple[Path, ...]:
    output_dir.mkdir(parents=True, exist_ok=True)
    transaction_rows = build_transaction_rows(analysis)
    quality_rows = [
        {
            "transaction_id": issue.transaction_id,
            "field": issue.field,
            "value": issue.value,
            "code": issue.code,
            "message": issue.message,
        }
        for issue in analysis.quality_issues
    ]
    shared_device_rows = [
        {
            "device_id": item.value,
            "customer_count": item.customer_count,
            "customers": ";".join(item.customers),
            "transaction_count": item.transaction_count,
            "transaction_ids": ";".join(str(i) for i in item.transaction_ids),
        }
        for item in analysis.shared_devices
    ]
    shared_ip_rows = [
        {
            "ip_address": item.value,
            "customer_count": item.customer_count,
            "customers": ";".join(item.customers),
            "transaction_count": item.transaction_count,
            "transaction_ids": ";".join(str(i) for i in item.transaction_ids),
        }
        for item in analysis.shared_ips
    ]
    card_rows = [
        {
            "customer": item.customer,
            "device_id": item.device_id,
            "small_transaction_ids": ";".join(
                str(i) for i in item.small_transaction_ids
            ),
            "big_transaction_id": item.big_transaction_id,
            "window_minutes": item.window_minutes,
        }
        for item in analysis.card_testing
    ]
    outputs = (
        (output_dir / "part1_transaction_evidence.csv", transaction_rows),
        (output_dir / "part1_quality_issues.csv", quality_rows),
        (output_dir / "part1_shared_devices.csv", shared_device_rows),
        (output_dir / "part1_shared_ips.csv", shared_ip_rows),
        (output_dir / "part1_card_testing.csv", card_rows),
        (output_dir / "part2_rule_metrics.csv", _metric_rows(analysis.metrics)),
        (
            output_dir / "sql_shared_devices.csv",
            [dict(row) for row in analysis.sql_rows],
        ),
    )
    for path, rows in outputs:
        _write_csv(path, rows)
    return tuple(path for path, _ in outputs)


def format_sql_rows(analysis: Analysis) -> str:
    lines = ["SQLite: devices used by more than one customer", ""]
    for row in analysis.sql_rows:
        lines.append(
            f"{row['device_id']} | customers={row['customers']} "
            f"({row['customer_count']}) | transactions={row['transaction_ids']} "
            f"({row['transaction_count']})"
        )
    if not analysis.sql_rows:
        lines.append("(no rows)")
    return "\n".join(lines) + "\n"


def format_report(analysis: Analysis) -> str:
    lines: list[str] = [
        "GEOTECH ACCOUNT-TAKEOVER CASE - DETERMINISTIC EVIDENCE REPORT",
        f"Source: {analysis.source_label}transactions.csv "
        f"({len(analysis.transactions)} rows) and reference snapshots in "
        f"{analysis.source_label}",
        "",
        "1. HARD DATA-QUALITY FAILURES",
    ]
    if analysis.quality_issues:
        for issue in analysis.quality_issues:
            lines.append(
                f"  #{issue.transaction_id} {issue.field}={issue.value} "
                f"[{issue.code}] {issue.message}"
            )
    else:
        lines.append("  (none)")

    lines.extend(["", "2. TRAVEL FROM EACH CUSTOMER'S PREVIOUS TRANSACTION"])
    lines.append("  threshold: > 900 km/h is treated as implausible commercial travel")
    lines.append(
        f"  {'tx':>2} {'cust':<5} {'prev':>4} {'km':>9} {'hours':>8} "
        f"{'km/h':>9} {'status':<28} flag"
    )
    customer_by_transaction = {
        item.transaction_id: item.customer for item in analysis.transactions
    }
    for item in sorted(analysis.travel, key=lambda entry: entry.transaction_id):
        lines.append(
            f"  {item.transaction_id:>2} "
            f"{customer_by_transaction[item.transaction_id]:<5} "
            f"{str(item.previous_transaction_id or '-'):>4} "
            f"{_number(item.distance_km, ',.0f'):>9} "
            f"{_number(item.elapsed_hours, '.1f'):>8} "
            f"{_number(item.speed_kmh, ',.0f'):>9} "
            f"{item.status:<28} {_flag(item.exceeds_plausible_speed)}"
        )

    lines.extend(["", "3. RULE A - IP COUNTRY VS GPS COUNTRY"])
    for item in analysis.rule_a:
        lines.append(
            f"  #{item.transaction_id:>2} IP={item.ip_country or '-':<2} "
            f"GPS={item.gps_country or '-':<2} {_flag(item.flagged):<14} "
            f"{item.reason}"
        )

    lines.extend(["", "4. SHARED DEVICES ACROSS CUSTOMERS (SQLite)", ""])
    lines.append(format_sql_rows(analysis).rstrip())

    lines.extend(["", "5. SHARED IPs ACROSS CUSTOMERS (weak-link check)"])
    if analysis.shared_ips:
        for item in analysis.shared_ips:
            lines.append(
                f"  {item.value} | customers={', '.join(item.customers)} | "
                f"transactions={','.join(str(i) for i in item.transaction_ids)}"
            )
    else:
        lines.append("  (none)")

    lines.extend(["", "6. CARD-TESTING BURST DIAGNOSTIC"])
    if analysis.card_testing:
        for alert in analysis.card_testing:
            lines.append(
                f"  {alert.customer}/{alert.device_id}: small "
                f"#{','.join(str(i) for i in alert.small_transaction_ids)} "
                f"-> big #{alert.big_transaction_id} within {alert.window_minutes} min"
            )
    else:
        lines.append("  (none)")

    lines.extend(
        ["", "7. RULE B - DAY BASELINE (and strict point-in-time sensitivity)"]
    )
    for day_result, strict_result in zip(
        analysis.rule_b_day, analysis.rule_b_transaction, strict=True
    ):
        if day_result.flagged or strict_result.flagged:
            lines.append(
                f"  #{day_result.transaction_id}: day={_flag(day_result.flagged)} "
                f"({day_result.reason}); strict={_flag(strict_result.flagged)} "
                f"({strict_result.reason})"
            )
    lines.append(
        "  flagged under day baseline: "
        + (
            ", ".join(
                str(item.transaction_id) for item in analysis.rule_b_day if item.flagged
            )
            or "none"
        )
    )
    lines.append(
        "  flagged under strict baseline: "
        + (
            ", ".join(
                str(item.transaction_id)
                for item in analysis.rule_b_transaction
                if item.flagged
            )
            or "none"
        )
    )

    lines.extend(["", "8. PART 2 - RULE METRICS AND REVIEW CAPACITY"])
    lines.append(
        f"  base rates: fraud={TOTAL_FRAUD_PER_DAY}/{TOTAL_TRANSACTIONS_PER_DAY} "
        f"({TOTAL_FRAUD_PER_DAY / TOTAL_TRANSACTIONS_PER_DAY:.2%}); "
        f"review capacity={REVIEW_CAPACITY_PER_DAY}/day"
    )
    lines.append(
        "  rule | flags | TP | FP | FN | precision | recall | F1 | "
        "review days | feasible | random-review TP"
    )
    for item in analysis.metrics:
        lines.append(
            f"  {item.rule} | {item.flagged_per_day} | {item.true_positives} | "
            f"{item.false_positives} | {item.false_negatives} | "
            f"{item.precision:.2%} | {item.recall:.2%} | {item.f1:.3f} | "
            f"{item.review_days_needed:.2f} | {_yes_no(item.capacity_feasible)} | "
            f"{item.expected_fraud_caught_under_random_review:.0f}"
        )

    lines.extend(
        [
            "",
            "9. NEW SIGNAL IMPLEMENTED: CROSS-ACCOUNT DEVICE REUSE",
            "  A device seen on >= 2 distinct customers is flagged. In this case: "
            + (
                "; ".join(
                    f"{item.value} -> {','.join(str(i) for i in item.transaction_ids)} "
                    f"({', '.join(item.customers)})"
                    for item in analysis.shared_devices
                )
                or "none"
            ),
            "  See geofraud.signals.shared_devices and README for false positives / "
            "fraud-ring adaptation.",
            "",
        ]
    )
    return "\n".join(lines)


def emit_report(
    output_dir: Path | None = None,
    sql_only: bool = False,
    data_dir: Path | None = None,
) -> None:
    analysis = build_analysis(data_dir)
    if sql_only:
        sys.stdout.write(format_sql_rows(analysis))
        return
    sys.stdout.write(format_report(analysis))
    if output_dir is not None:
        written = write_outputs(analysis, output_dir)
        sys.stdout.write("\nWrote: " + ", ".join(str(path) for path in written) + "\n")
