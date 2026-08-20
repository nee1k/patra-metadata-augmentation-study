from patra_augment.confidence import Source
from patra_augment.extract.pass1 import extract_datasheet, extract_model_card
from patra_augment.schema import AUGMENTABLE_DATASHEET_FIELDS, AUGMENTABLE_MODEL_CARD_FIELDS
from patra_augment.sources.base import SourceRecord

RICH_MODEL_README = """---
license: apache-2.0
---
# Demo Model

## Description
A demo text classification model fine-tuned from BERT.

## Output
Returns a label and confidence score.

```bibtex
@article{demo2024,
  title={Demo},
  author={A. Uthor},
  year={2024}
}
```
"""

RICH_MODEL_RECORD = SourceRecord(
    record_id="acme/demo-model",
    api_json={
        "id": "acme/demo-model",
        "author": "acme",
        "sha": "sha123",
        "tags": [
            "license:apache-2.0",
            "base_model:bert-base-uncased",
            "dataset:squad",
            "arxiv:2103.00020",
        ],
        "pipeline_tag": "text-classification",
        "library_name": "transformers",
    },
    readme=RICH_MODEL_README,
    source_url="https://huggingface.co/acme/demo-model",
    kind="model",
)

SPARSE_MODEL_RECORD = SourceRecord(
    record_id="acme/sparse-model",
    api_json={"id": "acme/sparse-model", "tags": []},
    readme="# Sparse\n",
    source_url="https://huggingface.co/acme/sparse-model",
    kind="model",
)


def test_extract_model_card_field_count_matches_schema():
    result = extract_model_card(RICH_MODEL_RECORD)
    assert set(result.keys()) == {f.key() for f in AUGMENTABLE_MODEL_CARD_FIELDS}


def test_extract_model_card_rich_record_is_mostly_filled():
    result = extract_model_card(RICH_MODEL_RECORD)
    filled = [v for v in result.values() if v.is_filled]
    # citation, foundational_model, input_data, category, etc. should all resolve
    assert result["citation"].is_filled
    assert result["citation"].source == Source.README_EXTRACTION.value
    assert result["foundational_model"].value == "bert-base-uncased"
    assert result["category"].source == Source.LOOKUP_MATCH.value
    assert len(filled) >= 15


def test_extract_model_card_sparse_record_known_null_count():
    result = extract_model_card(SPARSE_MODEL_RECORD)
    nulls = [k for k, v in result.items() if not v.is_filled]
    # No README sections, no tags -> every README/tag-derived field is null;
    # only the direct-copy-from-repo-id fields (name, ai_model_name,
    # documentation, ai_model_location) plus lookup fallbacks (which are
    # never null, just "other") survive.
    assert "citation" in nulls
    assert "foundational_model" in nulls
    assert "short_description" in nulls
    assert "full_description" in nulls
    assert "input_data" in nulls
    assert result["name"].is_filled
    assert result["category"].value == "other"
    assert result["category"].source == Source.LOOKUP_FALLBACK.value


def test_citation_never_hallucinated_when_absent():
    result = extract_model_card(SPARSE_MODEL_RECORD)
    assert result["citation"].value is None
    assert result["citation"].confidence == 0.0


def test_extract_datasheet_field_count_matches_schema():
    record = SourceRecord(
        record_id="acme/demo-dataset",
        api_json={
            "id": "acme/demo-dataset",
            "author": "acme",
            "sha": "sha456",
            "createdAt": "2023-01-01T00:00:00.000Z",
            "tags": ["license:cc-by-4.0", "format:parquet", "task_categories:text-classification"],
        },
        readme="# Demo Dataset\n\n## Description\nA dataset.\n\n## Size\n100 rows.\n",
        source_url="https://huggingface.co/datasets/acme/demo-dataset",
        kind="dataset",
    )
    result = extract_datasheet(record)
    assert set(result.keys()) == {f.key() for f in AUGMENTABLE_DATASHEET_FIELDS}
    assert result["publication_year"].value == "2023"
    assert result["resource_type_general"].value == "Text"
