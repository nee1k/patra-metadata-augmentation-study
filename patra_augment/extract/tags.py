"""HF tag-prefix extraction.

HF Hub tags carry structured facts as `prefix:value` strings, e.g.
`arxiv:2103.00020`, `base_model:bert-base-uncased`, `dataset:squad`,
`license:apache-2.0`, `size_categories:1K<n<10K`, `format:parquet`,
`task_categories:text-classification`. This pulls a given prefix's values
out of a repo's `tags` list.
"""

from __future__ import annotations


def tags_with_prefix(tags: list[str], prefix: str) -> list[str]:
    needle = f"{prefix}:"
    return [t[len(needle):] for t in tags if t.startswith(needle)]


def first_tag_with_prefix(tags: list[str], prefix: str) -> str | None:
    values = tags_with_prefix(tags, prefix)
    return values[0] if values else None


def arxiv_ids(tags: list[str]) -> list[str]:
    return tags_with_prefix(tags, "arxiv")


def base_models(tags: list[str]) -> list[str]:
    return tags_with_prefix(tags, "base_model")


def datasets(tags: list[str]) -> list[str]:
    return tags_with_prefix(tags, "dataset")


def license_tag(tags: list[str]) -> str | None:
    return first_tag_with_prefix(tags, "license")


def size_category(tags: list[str]) -> str | None:
    return first_tag_with_prefix(tags, "size_categories")


def formats(tags: list[str]) -> list[str]:
    return tags_with_prefix(tags, "format")


def task_categories(tags: list[str]) -> list[str]:
    return tags_with_prefix(tags, "task_categories")
