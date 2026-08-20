"""Markdown renderers. Everything here writes to `results/<run-id>/` --
`aggregate-results.md`, `corpus.md`, and `prompts.md` are the frozen
published record and are never touched by this code.
"""

from __future__ import annotations

import datetime as _dt
from pathlib import Path

from .confidence import Tier
from .metrics import AggregateMetrics
from .sources.base import SourceRecord


def new_run_id() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("run-%Y%m%dT%H%M%SZ")


_TIER_LABELS = {
    Tier.HIGH: "High (c ≥ 0.85)",
    Tier.MEDIUM: "Medium (0.50–0.85)",
    Tier.LOW: "Low (c < 0.50)",
    Tier.UNMAPPED: "Not mapped",
}
_TIER_ORDER = [Tier.HIGH, Tier.MEDIUM, Tier.LOW, Tier.UNMAPPED]


def render_method_comparison_table(
    results: dict[str, AggregateMetrics], *, card_kind: str
) -> str:
    """Same shape as aggregate-results.md's main table, for whichever
    methods were actually run (results keyed by "M1"/"M2"/"M3"/"deployed").
    """
    methods = [m for m in ("M1", "M2", "M3", "deployed") if m in results]
    header = "| Metric | " + " | ".join(methods) + " |"
    sep = "|---|" + "|".join(["---"] * len(methods)) + "|"
    rows = [header, sep]
    for label, attr in (
        (f"{card_kind} Completeness", "completeness"),
        (f"{card_kind} Confidence", "overall_confidence"),
        (f"{card_kind} Accuracy", "mean_accuracy"),
    ):
        cells = [f"{getattr(results[m], attr):.2f}" for m in methods]
        rows.append(f"| {label} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def render_trust_tier_table(agg: AggregateMetrics, *, label: str) -> str:
    total_n = sum(tb.n for tb in agg.tiers)
    by_tier = {tb.tier: tb for tb in agg.tiers}
    lines = [
        f"### {label}",
        "",
        "| Trust level | n | % | acc |",
        "|---|---|---|---|",
    ]
    for tier in _TIER_ORDER:
        tb = by_tier.get(tier)
        if tb is None:
            continue
        pct = (tb.n / total_n * 100) if total_n else 0.0
        acc = f"{tb.mean_accuracy:.2f}" if tb.mean_accuracy is not None else "—"
        lines.append(f"| {_TIER_LABELS[tier]} | {tb.n} | {pct:.1f} | {acc} |")
    lines.append(f"| **Decisions** | **{total_n}** | | |")
    lines.append("")
    lines.append(f"ECE: {agg.ece:.2f}")
    return "\n".join(lines)


def render_corpus_manifest(
    records: list[SourceRecord],
    *,
    title: str,
    selection_note: str,
    downloads: dict[str, int] | None = None,
) -> str:
    """corpus.md's table format: `# | repository | downloads`. `downloads`
    maps record_id -> count when available (HF only); omitted for GDEX
    (volume instead, see render_gdex_manifest).
    """
    lines = [f"## {title}", "", selection_note, ""]
    if downloads is not None:
        lines += ["| # | HuggingFace repository | Downloads |", "|---|---|---|"]
        for i, record in enumerate(records, 1):
            count = downloads.get(record.record_id, 0)
            lines.append(f"| {i} | `{record.record_id}` | {count:,} |")
    else:
        lines += ["| # | Record |", "|---|---|"]
        for i, record in enumerate(records, 1):
            lines.append(f"| {i} | `{record.record_id}` |")
    return "\n".join(lines)


def render_gdex_manifest(entries: list[dict], *, title: str = "NCAR GDEX corpus") -> str:
    lines = [
        f"## {title}",
        "",
        f"{len(entries)} AI-Ready datasets.",
        "",
        "| # | Dataset | Volume |",
        "|---|---|---|",
    ]
    for i, entry in enumerate(entries, 1):
        lines.append(f"| {i} | `{entry['id']}` {entry.get('title', '')} | {entry.get('volume', '—')} |")
    return "\n".join(lines)


def write_text(results_dir: str | Path, run_id: str, filename: str, content: str) -> Path:
    out_dir = Path(results_dir) / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    path.write_text(content)
    return path
