from patra_augment.confidence import Tier, TierBin
from patra_augment.metrics import AggregateMetrics
from patra_augment.report import (
    render_corpus_manifest,
    render_gdex_manifest,
    render_method_comparison_table,
    render_trust_tier_table,
)
from patra_augment.sources.base import SourceRecord


def test_render_corpus_manifest_matches_corpus_md_table_shape():
    records = [
        SourceRecord("acme/one", {}, "", "https://huggingface.co/acme/one", "model"),
        SourceRecord("acme/two", {}, "", "https://huggingface.co/acme/two", "model"),
    ]
    downloads = {"acme/one": 1234567, "acme/two": 0}
    markdown = render_corpus_manifest(
        records, title="HuggingFace model corpus", selection_note="Selection: test", downloads=downloads
    )
    assert "| # | HuggingFace repository | Downloads |" in markdown
    assert "| 1 | `acme/one` | 1,234,567 |" in markdown
    assert "| 2 | `acme/two` | 0 |" in markdown


def test_render_gdex_manifest_matches_corpus_md_table_shape():
    entries = [{"id": "d010092", "title": "CESM2 LENS", "volume": "340.7 TB"}]
    markdown = render_gdex_manifest(entries)
    assert "| 1 | `d010092` CESM2 LENS | 340.7 TB |" in markdown


def test_render_method_comparison_table_only_includes_run_methods():
    agg = AggregateMetrics(
        n_cards=10, completeness=0.84, overall_confidence=0.81, mean_accuracy=0.85, tiers=[], ece=0.1
    )
    markdown = render_method_comparison_table({"M1": agg}, card_kind="MC")
    assert "| Metric | M1 |" in markdown
    assert "M2" not in markdown
    assert "| MC Completeness | 0.84 |" in markdown


def test_render_trust_tier_table_reports_decisions_and_ece():
    agg = AggregateMetrics(
        n_cards=10,
        completeness=0.9045,
        overall_confidence=0.85,
        mean_accuracy=0.85,
        tiers=[
            TierBin(Tier.HIGH, 196, 0.95, 0.85),
            TierBin(Tier.MEDIUM, 3, 0.60, 0.83),
            TierBin(Tier.UNMAPPED, 21, 0.0, None),
        ],
        ece=0.10,
    )
    markdown = render_trust_tier_table(agg, label="Trust-Tier Distribution")
    assert "| **Decisions** | **220** | | |" in markdown
    assert "89.1" in markdown
    assert "ECE: 0.10" in markdown
