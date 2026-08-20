"""Confidence-by-source table, trust tiers, and the calibration metrics
built on top of them.

Everything here is Table I / the "Metric definitions" section of
aggregate-results.md, translated into code: confidence is assigned from
*where a value came from*, never from the value itself, and the derived
metrics (ECE, calibration gap) are pinned against the paper's published
numbers in tests/test_confidence.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Source(str, Enum):
    DIRECT_COPY = "direct_copy"
    LOOKUP_MATCH = "lookup_match"
    README_EXTRACTION = "readme_extraction"
    LOOKUP_FALLBACK = "lookup_fallback"
    LLM_GENERATED = "llm_generated"
    EMPTY = "empty"


# aggregate-results.md, "Metric definitions" -> confidence-by-source table.
CONFIDENCE_BY_SOURCE: dict[Source, float] = {
    Source.DIRECT_COPY: 1.00,
    Source.LOOKUP_MATCH: 0.95,
    Source.README_EXTRACTION: 0.90,
    Source.LOOKUP_FALLBACK: 0.60,
    # Source.LLM_GENERATED has no fixed value: the model self-reports c in
    # its JSON response, per the prompt templates' "confidence" field.
    Source.EMPTY: 0.00,
}

VERIFICATION_PENALTY = 0.1  # M3 pass 3: corrected fields lose 0.1 confidence.

HIGH_THRESHOLD = 0.85
MEDIUM_THRESHOLD = 0.50


class Tier(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNMAPPED = "unmapped"  # empty / null field -- not simply "low" confidence


def confidence_for_source(source: Source, llm_reported: float | None = None) -> float:
    if source is Source.LLM_GENERATED:
        if llm_reported is None:
            raise ValueError("LLM_GENERATED source requires llm_reported confidence")
        return llm_reported
    return CONFIDENCE_BY_SOURCE[source]


def tier_for(value, confidence: float) -> Tier:
    if value is None:
        return Tier.UNMAPPED
    if confidence >= HIGH_THRESHOLD:
        return Tier.HIGH
    if confidence >= MEDIUM_THRESHOLD:
        return Tier.MEDIUM
    return Tier.LOW


@dataclass
class TierBin:
    tier: Tier
    n: int
    mean_confidence: float
    mean_accuracy: float | None  # None when no judge scores are available for the bin


def expected_calibration_error(bins: list[TierBin]) -> float:
    """ECE = sum_bins (n_b / n_filled) * |mean_conf_b - mean_acc_b|, filled fields only.

    Validated in tests/test_confidence.py against the paper's published
    figures: the model-card trust-tier distribution (196 high, 3 medium, out
    of 220 decisions) yields ECE ~= 0.10, matching aggregate-results.md's
    "datasheet ECE 0.35 there, vs. 0.10 on model cards", when each bin's mean
    confidence is the representative value implied by CONFIDENCE_BY_SOURCE:
    high-tier fields are direct-copy/lookup-match/README-extraction sources
    (0.90-1.00, so ~0.95), medium-tier fields can only be LOOKUP_FALLBACK
    (exactly 0.60, the sole discrete source landing in [0.50, 0.85)).
    Unmapped (null) fields are excluded -- they have no accuracy to compare
    against, consistent with "filled fields only".
    """
    filled = [b for b in bins if b.tier is not Tier.UNMAPPED and b.mean_accuracy is not None]
    n_filled = sum(b.n for b in filled)
    if n_filled == 0:
        return 0.0
    return sum(
        (b.n / n_filled) * abs(b.mean_confidence - b.mean_accuracy) for b in filled
    )


def calibration_gap(overall_confidence: float, mean_accuracy: float) -> float:
    """|OverallConf - mean(Accuracy)|; > 0.05 is considered overconfident."""
    return abs(overall_confidence - mean_accuracy)
