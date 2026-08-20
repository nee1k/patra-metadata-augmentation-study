"""README heading-section parsing.

Splits a README body into `{heading_text_lowercased: body_text}` by ATX
(`#`/`##`/...) headings, and provides a small alias table so a field like
`short_description` can pull from any of "Description" / "Overview" /
"Summary" -- READMEs are not consistent about which heading name they use.
"""

from __future__ import annotations

import re

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)

SECTION_ALIASES: dict[str, list[str]] = {
    "description": ["description", "overview", "summary", "model description", "about"],
    "output": ["output", "outputs", "output data", "output format"],
    "size": ["size", "dataset size", "data size", "dataset statistics"],
    "usage": ["usage", "how to use", "getting started", "quickstart"],
    "limitations": ["limitations", "known limitations", "caveats", "bias"],
}


def split_sections(body: str) -> dict[str, str]:
    matches = list(_HEADING_RE.finditer(body))
    sections: dict[str, str] = {}
    for i, match in enumerate(matches):
        heading = match.group(2).strip().lower()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        text = body[start:end].strip()
        if heading not in sections:  # first occurrence wins
            sections[heading] = text
    return sections


def find_section(body: str, alias_key: str) -> str | None:
    sections = split_sections(body)
    for alias in SECTION_ALIASES.get(alias_key, [alias_key]):
        if alias in sections and sections[alias]:
            return sections[alias]
    return None


def leading_paragraph(body: str) -> str | None:
    """The first non-empty paragraph before the first *subsection* heading --
    often the closest thing a README has to a short description when there's
    no explicit "Description" section. Tries the text before any heading
    first (the no-title case), then the preamble between an H1 title and the
    next heading (the common case: `# Model Name\n\nParagraph\n\n## Section`).
    """
    matches = list(_HEADING_RE.finditer(body))
    if not matches:
        chunks = [body]
    else:
        before_first = body[: matches[0].start()]
        after_first_before_second = body[matches[0].end() : (matches[1].start() if len(matches) > 1 else len(body))]
        chunks = [before_first, after_first_before_second]

    for chunk in chunks:
        for para in chunk.split("\n\n"):
            para = para.strip()
            if para and not para.startswith("!["):  # skip banner images
                return para
    return None
