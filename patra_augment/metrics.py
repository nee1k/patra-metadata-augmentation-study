"""Completeness, confidence, accuracy, calibration gap, ECE, and trust-tier
rollups -- the numbers behind every table in aggregate-results.md.

All functions operate on a single card's `dict[field_key, FieldValue]` plus
its judge scores (`dict[field_key, float]`, values in {0.0, 0.5, 1.0} per
judge.py); `aggregate_cards` rolls a list of per-card results up to the
method-level summary aggregate-results.md reports.
"""

from __future__ import annotations

from dataclasses import dataclass

from .confidence import Tier, TierBin, calibration_gap, expected_calibration_error, tier_for
from .provenance import FieldValue

FieldMap = dict[str, FieldValue]
JudgeScores = dict[str, float]


def completeness(fields: FieldMap) -> float:
    if not fields:
        return 0.0
    filled = sum(1 for v in fields.values() if v.is_filled)
    return filled / len(fields)


def overall_confidence(fields: FieldMap) -> float:
    """Mean of attribute confidences; empty fields contribute 0 (they carry
    Source.EMPTY / confidence 0.0 already, see extract/pass1.py)."""
    if not fields:
        return 0.0
    return sum(v.confidence for v in fields.values()) / len(fields)


def mean_accuracy(judge_scores: JudgeScores) -> float:
    """Mean judge score over the filled, scored fields."""
    if not judge_scores:
        return 0.0
    return sum(judge_scores.values()) / len(judge_scores)


def trust_tier_distribution(fields: FieldMap, judge_scores: JudgeScores) -> list[TierBin]:
    grouped: dict[Tier, list[FieldValue]] = {t: [] for t in Tier}
    for value in fields.values():
        grouped[tier_for(value.value, value.confidence)].append(value)

    bins: list[TierBin] = []
    for tier, values in grouped.items():
        if not values:
            continue
        mean_conf = sum(v.confidence for v in values) / len(values)
        scored = [judge_scores[v.field] for v in values if v.field in judge_scores]
        mean_acc = (sum(scored) / len(scored)) if scored else None
        bins.append(TierBin(tier=tier, n=len(values), mean_confidence=mean_conf, mean_accuracy=mean_acc))
    return bins


def ece(fields: FieldMap, judge_scores: JudgeScores) -> float:
    return expected_calibration_error(trust_tier_distribution(fields, judge_scores))


def gap(fields: FieldMap, judge_scores: JudgeScores) -> float:
    return calibration_gap(overall_confidence(fields), mean_accuracy(judge_scores))


@dataclass
class CardMetrics:
    record_id: str
    completeness: float
    overall_confidence: float
    mean_accuracy: float
    gap: float
    ece: float
    tiers: list[TierBin]


def card_metrics(record_id: str, fields: FieldMap, judge_scores: JudgeScores) -> CardMetrics:
    return CardMetrics(
        record_id=record_id,
        completeness=completeness(fields),
        overall_confidence=overall_confidence(fields),
        mean_accuracy=mean_accuracy(judge_scores),
        gap=gap(fields, judge_scores),
        ece=ece(fields, judge_scores),
        tiers=trust_tier_distribution(fields, judge_scores),
    )


@dataclass
class AggregateMetrics:
    n_cards: int
    completeness: float
    overall_confidence: float
    mean_accuracy: float
    tiers: list[TierBin]
    ece: float


def aggregate_cards(cards: list[CardMetrics]) -> AggregateMetrics:
    """Simple mean-of-means across cards for completeness/confidence/accuracy
    (matching aggregate-results.md's per-method columns), plus a
    decision-level tier pool (matching the trust-tier tables, which report
    counts in units of "decisions" -- fields, not cards).
    """
    if not cards:
        return AggregateMetrics(0, 0.0, 0.0, 0.0, [], 0.0)

    pooled_tiers: dict[Tier, list[TierBin]] = {}
    for card in cards:
        for tb in card.tiers:
            pooled_tiers.setdefault(tb.tier, []).append(tb)

    merged_bins: list[TierBin] = []
    for tier, bins in pooled_tiers.items():
        n = sum(b.n for b in bins)
        mean_conf = sum(b.mean_confidence * b.n for b in bins) / n
        scored_bins = [b for b in bins if b.mean_accuracy is not None]
        n_scored = sum(b.n for b in scored_bins)
        mean_acc = (
            sum(b.mean_accuracy * b.n for b in scored_bins) / n_scored if n_scored else None
        )
        merged_bins.append(TierBin(tier=tier, n=n, mean_confidence=mean_conf, mean_accuracy=mean_acc))

    return AggregateMetrics(
        n_cards=len(cards),
        completeness=sum(c.completeness for c in cards) / len(cards),
        overall_confidence=sum(c.overall_confidence for c in cards) / len(cards),
        mean_accuracy=sum(c.mean_accuracy for c in cards) / len(cards),
        tiers=merged_bins,
        ece=expected_calibration_error(merged_bins),
    )
