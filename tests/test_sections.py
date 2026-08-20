from patra_augment.extract.sections import find_section, leading_paragraph, split_sections

BODY = """# Demo Model

This is the leading paragraph before any section heading.

## Overview

An overview of the model architecture and intent.

## Output

Returns a label and a confidence score.

## Limitations

Does not generalize well outside its training distribution.
"""


def test_split_sections():
    sections = split_sections(BODY)
    assert "overview" in sections
    assert "output" in sections
    assert sections["output"] == "Returns a label and a confidence score."


def test_find_section_via_alias():
    # "description" aliases to "overview" among others (SECTION_ALIASES).
    assert find_section(BODY, "description") == "An overview of the model architecture and intent."
    assert find_section(BODY, "output") == "Returns a label and a confidence score."


def test_find_section_missing_alias_returns_none():
    assert find_section(BODY, "size") is None


def test_leading_paragraph():
    para = leading_paragraph(BODY)
    assert para == "This is the leading paragraph before any section heading."


def test_leading_paragraph_skips_banner_image():
    body = "![banner](https://example.com/banner.png)\n\nActual first paragraph.\n\n## Heading\n"
    assert leading_paragraph(body) == "Actual first paragraph."


def test_first_occurrence_wins_on_duplicate_headings():
    body = "## Output\nFirst.\n## Output\nSecond.\n"
    assert split_sections(body)["output"] == "First."
