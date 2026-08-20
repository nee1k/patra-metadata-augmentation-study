from patra_augment.extract.tags import (
    arxiv_ids,
    base_models,
    datasets,
    formats,
    license_tag,
    size_category,
    task_categories,
)


def test_tag_prefix_extraction():
    tags = [
        "license:apache-2.0",
        "arxiv:2103.00020",
        "arxiv:1910.09700",
        "base_model:bert-base-uncased",
        "dataset:squad",
        "dataset:glue",
        "size_categories:1K<n<10K",
        "format:parquet",
        "task_categories:text-classification",
        "not-a-prefixed-tag",
    ]
    assert license_tag(tags) == "apache-2.0"
    assert arxiv_ids(tags) == ["2103.00020", "1910.09700"]
    assert base_models(tags) == ["bert-base-uncased"]
    assert datasets(tags) == ["squad", "glue"]
    assert size_category(tags) == "1K<n<10K"
    assert formats(tags) == ["parquet"]
    assert task_categories(tags) == ["text-classification"]


def test_tag_prefix_extraction_empty():
    assert license_tag([]) is None
    assert arxiv_ids([]) == []
    assert base_models(["random-tag"]) == []
