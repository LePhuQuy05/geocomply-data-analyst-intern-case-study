"""Rule evaluation metrics and review-capacity arithmetic for Part 2."""

from collections.abc import Sequence
from dataclasses import dataclass

from geofraud.models import RuleDefinition

TOTAL_TRANSACTIONS_PER_DAY = 50_000
TOTAL_FRAUD_PER_DAY = 200
REVIEW_CAPACITY_PER_DAY = 300


@dataclass(frozen=True)
class RuleMetrics:
    rule: str
    logic: str
    flagged_per_day: int
    confirmed_fraud_among_flagged: int
    total_transactions: int
    total_fraud: int
    review_capacity: int

    @property
    def true_positives(self) -> int:
        return self.confirmed_fraud_among_flagged

    @property
    def false_positives(self) -> int:
        return self.flagged_per_day - self.true_positives

    @property
    def false_negatives(self) -> int:
        return self.total_fraud - self.true_positives

    @property
    def true_negatives(self) -> int:
        return (
            self.total_transactions
            - self.true_positives
            - self.false_positives
            - self.false_negatives
        )

    @property
    def precision(self) -> float:
        return (
            self.true_positives / self.flagged_per_day if self.flagged_per_day else 0.0
        )

    @property
    def recall(self) -> float:
        return self.true_positives / self.total_fraud if self.total_fraud else 0.0

    @property
    def f1(self) -> float:
        denominator = self.precision + self.recall
        return 2.0 * self.precision * self.recall / denominator if denominator else 0.0

    @property
    def false_positive_rate(self) -> float:
        negatives = self.false_positives + self.true_negatives
        return self.false_positives / negatives if negatives else 0.0

    @property
    def flag_rate(self) -> float:
        return (
            self.flagged_per_day / self.total_transactions
            if self.total_transactions
            else 0.0
        )

    @property
    def capacity_feasible(self) -> bool:
        return self.flagged_per_day <= self.review_capacity

    @property
    def review_days_needed(self) -> float:
        return (
            self.flagged_per_day / self.review_capacity
            if self.review_capacity
            else float("inf")
        )

    @property
    def reviewable_fraction(self) -> float:
        if not self.flagged_per_day:
            return 1.0
        return min(1.0, self.review_capacity / self.flagged_per_day)

    @property
    def expected_fraud_caught_under_random_review(self) -> float:
        """Expected TP if only capacity flags are reviewed, selected at random."""

        return self.true_positives * self.reviewable_fraction

    @property
    def capacity_constrained_recall(self) -> float:
        """Recall if the analyst queue is filled randomly up to capacity."""

        return self.recall * self.reviewable_fraction


def evaluate_rule(
    rule: RuleDefinition,
    total_transactions: int = TOTAL_TRANSACTIONS_PER_DAY,
    total_fraud: int = TOTAL_FRAUD_PER_DAY,
    review_capacity: int = REVIEW_CAPACITY_PER_DAY,
) -> RuleMetrics:
    if total_transactions <= 0 or total_fraud < 0 or review_capacity < 0:
        raise ValueError("counts and capacity must be non-negative")
    if total_fraud > total_transactions:
        raise ValueError("total_fraud cannot exceed total_transactions")
    if rule.confirmed_fraud_among_flagged > rule.flagged_per_day:
        raise ValueError("confirmed fraud cannot exceed flagged transactions")
    if rule.flagged_per_day > total_transactions:
        raise ValueError("flagged cannot exceed total transactions")
    if rule.confirmed_fraud_among_flagged > total_fraud:
        raise ValueError("confirmed fraud cannot exceed total fraud")
    return RuleMetrics(
        rule=rule.rule,
        logic=rule.logic,
        flagged_per_day=rule.flagged_per_day,
        confirmed_fraud_among_flagged=rule.confirmed_fraud_among_flagged,
        total_transactions=total_transactions,
        total_fraud=total_fraud,
        review_capacity=review_capacity,
    )


def evaluate_rules(
    rules: Sequence[RuleDefinition],
    total_transactions: int = TOTAL_TRANSACTIONS_PER_DAY,
    total_fraud: int = TOTAL_FRAUD_PER_DAY,
    review_capacity: int = REVIEW_CAPACITY_PER_DAY,
) -> tuple[RuleMetrics, ...]:
    return tuple(
        evaluate_rule(
            rule,
            total_transactions=total_transactions,
            total_fraud=total_fraud,
            review_capacity=review_capacity,
        )
        for rule in rules
    )
