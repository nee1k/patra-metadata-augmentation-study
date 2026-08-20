import math

import pytest

from patra_augment.confidence import (
    CONFIDENCE_BY_SOURCE,
    HIGH_THRESHOLD,
    MEDIUM_THRESHOLD,
    Source,
    Tier,
    TierBin,
    calibration_gap,
    confidence_for_source,
    expected_calibration_error,
    tier_for,
)


def test_confidence_by_source_table_matches_table_i():
    assert CONFIDENCE_BY_SOURCE[Source.DIRECT_COPY] == 1.00
    assert CONFIDENCE_BY_SOURCE[Source.LOOKUP_MATCH] == 0.95
    assert CONFIDENCE_BY_SOURCE[Source.README_EXTRACTION] == 0.90
    assert CONFIDENCE_BY_SOURCE[Source.LOOKUP_FALLBACK] == 0.60
    assert CONFIDENCE_BY_SOURCE[Source.EMPTY] == 0.00


def test_llm_generated_requires_explicit_confidence():
    assert confidence_for_source(Source.LLM_GENERATED, llm_reported=0.73) == 0.73
    try:
        confidence_for_source(Source.LLM_GENERATED)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_tier_boundaries():
    assert tier_for("x", HIGH_THRESHOLD) is Tier.HIGH
    assert tier_for("x", HIGH_THRESHOLD - 0.01) is Tier.MEDIUM
    assert tier_for("x", MEDIUM_THRESHOLD) is Tier.MEDIUM
    assert tier_for("x", MEDIUM_THRESHOLD - 0.01) is Tier.LOW
    assert tier_for("x", 0.0) is Tier.LOW
    # A null value is "unmapped" regardless of the (nominal) confidence.
    assert tier_for(None, 0.95) is Tier.UNMAPPED


def test_calibration_gap():
    assert calibration_gap(0.90, 0.85) == pytest.approx(0.05)
    assert calibration_gap(0.85, 0.90) == pytest.approx(0.05)


def test_ece_matches_published_model_card_figure():
    """aggregate-results.md's trust-tier table: 196 high / 3 medium / 21
    unmapped (out of 220 decisions), with the paper's calibration section
    reporting model-card ECE ~= 0.10. High-tier fields are direct-copy /
    lookup-match / README-extraction sources (0.90-1.00), so ~0.95 is the
    representative mean; medium-tier fields can only be the single discrete
    source landing in [0.50, 0.85) -- LOOKUP_FALLBACK, exactly 0.60. Bin
    accuracies are the published per-tier judge accuracies.
    """
    bins = [
        TierBin(tier=Tier.HIGH, n=196, mean_confidence=0.95, mean_accuracy=0.85),
        TierBin(tier=Tier.MEDIUM, n=3, mean_confidence=0.60, mean_accuracy=0.83),
        TierBin(tier=Tier.UNMAPPED, n=21, mean_confidence=0.0, mean_accuracy=None),
    ]
    result = expected_calibration_error(bins)
    assert math.isclose(result, 0.10, abs_tol=0.01)


def test_ece_excludes_unmapped_fields():
    bins_without_unmapped = [
        TierBin(tier=Tier.HIGH, n=196, mean_confidence=0.95, mean_accuracy=0.85),
        TierBin(tier=Tier.MEDIUM, n=3, mean_confidence=0.60, mean_accuracy=0.83),
    ]
    bins_with_unmapped = bins_without_unmapped + [
        TierBin(tier=Tier.UNMAPPED, n=999, mean_confidence=0.0, mean_accuracy=None)
    ]
    assert expected_calibration_error(bins_without_unmapped) == expected_calibration_error(
        bins_with_unmapped
    )


def test_ece_of_empty_bins_is_zero():
    assert expected_calibration_error([]) == 0.0
