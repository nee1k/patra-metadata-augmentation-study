"""README YAML frontmatter parsing.

HF READMEs open with a `---`-delimited YAML block carrying much of the same
structured data as the tags list (license, datasets, base_model, ...) plus
free fields like `pipeline_tag`, `library_name`. Parsed separately from the
API JSON's `tags` because a repo's frontmatter and its resolved tags can
disagree, and pass 1 prefers whichever is present for a given field.
"""

from __future__ import annotations

from typing import Any

import yaml


def parse_frontmatter(readme: str) -> dict[str, Any]:
    stripped = readme.lstrip()
    if not stripped.startswith("---"):
        return {}
    parts = stripped.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        data = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def body_without_frontmatter(readme: str) -> str:
    stripped = readme.lstrip()
    if not stripped.startswith("---"):
        return readme
    parts = stripped.split("---", 2)
    if len(parts) < 3:
        return readme
    return parts[2].lstrip("\n")
