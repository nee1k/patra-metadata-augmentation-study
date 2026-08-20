from patra_augment.extract.bibtex import extract_citation, find_bibtex_block

README_WITH_FENCED_BIBTEX = """# Model

```bibtex
@article{smith2023demo,
  title={A Demo Paper},
  author={Smith, Jane},
  year={2023}
}
```
"""

README_WITH_BARE_BIBTEX = """# Model

Citation:

@inproceedings{doe2022example,
  title={An Example},
  author={Doe, John},
  year={2022}
}
"""


def test_find_bibtex_block_fenced():
    block = find_bibtex_block(README_WITH_FENCED_BIBTEX)
    assert block is not None
    assert "smith2023demo" in block


def test_find_bibtex_block_bare():
    block = find_bibtex_block(README_WITH_BARE_BIBTEX)
    assert block is not None
    assert "doe2022example" in block


def test_find_bibtex_block_missing():
    assert find_bibtex_block("# No citation here\n") is None


def test_extract_citation_prefers_bibtex_over_arxiv():
    citation, source_field = extract_citation(README_WITH_FENCED_BIBTEX, ["arxiv:2103.00020"])
    assert "smith2023demo" in citation
    assert source_field == "bibtex"


def test_extract_citation_falls_back_to_arxiv():
    citation, source_field = extract_citation("# No bibtex\n", ["arxiv:2103.00020"])
    assert citation == "arXiv:2103.00020"
    assert source_field == "tag:arxiv"


def test_extract_citation_none_when_nothing_found():
    citation, source_field = extract_citation("# Nothing\n", [])
    assert citation is None
    assert source_field is None
