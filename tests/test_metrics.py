import pytest

from geofraud.metrics import (
    REVIEW_CAPACITY_PER_DAY,
    TOTAL_FRAUD_PER_DAY,
    TOTAL_TRANSACTIONS_PER_DAY,
    evaluate_rule,
    evaluate_rules,
)
from geofraud.models import RuleDefinition


def test_rule_a_metrics(
    rules: tuple[RuleDefinition, ...],
) -> None:
    rule_a = next(rule for rule in rules if rule.rule == "A")
    metrics = evaluate_rule(rule_a)

    assert metrics.true_positives == 150
    assert metrics.false_positives == 1350
    assert metrics.false_negatives == 50
    assert metrics.true_negatives == 48_450
    assert metrics.precision == pytest.approx(0.10)
    assert metrics.recall == pytest.approx(0.75)
    assert metrics.f1 == pytest.approx(0.17647, abs=0.0001)
    assert metrics.capacity_feasible is False
    assert metrics.review_days_needed == pytest.approx(5.0)
    assert metrics.reviewable_fraction == pytest.approx(0.2)
    assert metrics.expected_fraud_caught_under_random_review == pytest.approx(30.0)
    assert metrics.capacity_constrained_recall == pytest.approx(0.15)
    assert metrics.flag_rate == pytest.approx(0.03)
    assert metrics.false_positive_rate == pytest.approx(0.0271084, abs=0.0001)


def test_rule_b_metrics(
    rules: tuple[RuleDefinition, ...],
) -> None:
    rule_b = next(rule for rule in rules if rule.rule == "B")
    metrics = evaluate_rule(rule_b)

    assert metrics.true_positives == 90
    assert metrics.false_positives == 160
    assert metrics.false_negatives == 110
    assert metrics.true_negatives == 49_640
    assert metrics.precision == pytest.approx(0.36)
    assert metrics.recall == pytest.approx(0.45)
    assert metrics.f1 == pytest.approx(0.4)
    assert metrics.capacity_feasible is True
    assert metrics.review_days_needed == pytest.approx(0.833333, abs=0.001)
    assert metrics.reviewable_fraction == 1.0
    assert metrics.expected_fraud_caught_under_random_review == pytest.approx(90.0)
    assert metrics.capacity_constrained_recall == pytest.approx(0.45)
    assert metrics.flag_rate == pytest.approx(0.005)
    assert metrics.false_positive_rate == pytest.approx(0.00321285, abs=0.0001)


def test_evaluate_rules_uses_case_constants_and_returns_both(
    rules: tuple[RuleDefinition, ...],
) -> None:
    metrics = evaluate_rules(rules)

    assert [item.rule for item in metrics] == ["A", "B"]
    assert metrics[0].total_transactions == TOTAL_TRANSACTIONS_PER_DAY
    assert metrics[0].total_fraud == TOTAL_FRAUD_PER_DAY
    assert metrics[0].review_capacity == REVIEW_CAPACITY_PER_DAY


def test_rule_within_capacity_is_fully_reviewable() -> None:
    rule = RuleDefinition(
        rule="C",
        logic="toy",
        flagged_per_day=100,
        confirmed_fraud_among_flagged=20,
    )
    metrics = evaluate_rule(rule, review_capacity=300)

    assert metrics.capacity_feasible is True
    assert metrics.reviewable_fraction == 1.0
    assert metrics.expected_fraud_caught_under_random_review == pytest.approx(20.0)
    assert metrics.capacity_constrained_recall == pytest.approx(0.1)


def test_rule_over_capacity_scales_random_review_expectation() -> None:
    rule = RuleDefinition(
        rule="C",
        logic="toy",
        flagged_per_day=1000,
        confirmed_fraud_among_flagged=100,
    )
    metrics = evaluate_rule(rule, review_capacity=300)

    assert metrics.reviewable_fraction == pytest.approx(0.3)
    assert metrics.expected_fraud_caught_under_random_review == pytest.approx(30.0)
    assert metrics.capacity_constrained_recall == pytest.approx(0.15)


def test_evaluate_rule_rejects_inconsistent_counts() -> None:
    bad = RuleDefinition(
        rule="bad",
        logic="toy",
        flagged_per_day=100,
        confirmed_fraud_among_flagged=101,
    )
    with pytest.raises(ValueError, match="confirmed fraud cannot exceed flagged"):
        evaluate_rule(bad)


def test_evaluate_rule_rejects_non_positive_total_transactions() -> None:
    rule = RuleDefinition("C", "toy", 100, 20)
    with pytest.raises(ValueError, match="non-negative"):
        evaluate_rule(rule, total_transactions=0)
