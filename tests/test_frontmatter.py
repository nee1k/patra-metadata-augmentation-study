from patra_augment.extract.frontmatter import body_without_frontmatter, parse_frontmatter

README_WITH_FRONTMATTER = """---
license: mit
pipeline_tag: text-classification
tags:
  - foo
  - bar
---
# My Model

Some body text.
"""

README_WITHOUT_FRONTMATTER = "# My Model\n\nJust a body, no frontmatter.\n"


def test_parse_frontmatter():
    data = parse_frontmatter(README_WITH_FRONTMATTER)
    assert data["license"] == "mit"
    assert data["pipeline_tag"] == "text-classification"
    assert data["tags"] == ["foo", "bar"]


def test_parse_frontmatter_missing():
    assert parse_frontmatter(README_WITHOUT_FRONTMATTER) == {}


def test_body_without_frontmatter():
    body = body_without_frontmatter(README_WITH_FRONTMATTER)
    assert "license: mit" not in body
    assert body.strip().startswith("# My Model")


def test_body_without_frontmatter_passthrough():
    assert body_without_frontmatter(README_WITHOUT_FRONTMATTER) == README_WITHOUT_FRONTMATTER


def test_parse_frontmatter_malformed_yaml_does_not_raise():
    malformed = "---\n: not valid yaml : [\n---\nBody\n"
    assert parse_frontmatter(malformed) == {}
