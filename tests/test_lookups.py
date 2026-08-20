from patra_augment.confidence import Source
from patra_augment.extract import lookups


def test_lookup_match():
    value, source = lookups.lookup(lookups.PIPELINE_TAG_TO_CATEGORY, "text-classification")
    assert value == "classification"
    assert source is Source.LOOKUP_MATCH


def test_lookup_fallback_lands_on_other():
    value, source = lookups.lookup(lookups.PIPELINE_TAG_TO_CATEGORY, "some-unseen-pipeline-tag")
    assert value == "other"
    assert source is Source.LOOKUP_FALLBACK


def test_lookup_fallback_on_missing_key():
    value, source = lookups.lookup(lookups.LIBRARY_NAME_TO_FRAMEWORK, None)
    assert value == "other"
    assert source is Source.LOOKUP_FALLBACK


def test_lookup_any_first_match_wins():
    value, source = lookups.lookup_any(
        lookups.TASK_CATEGORY_TO_RESOURCE_TYPE, ["nonexistent", "image-classification"]
    )
    assert value == "Image"
    assert source is Source.LOOKUP_MATCH


def test_lookup_any_fallback_when_no_keys_match():
    value, source = lookups.lookup_any(lookups.TASK_CATEGORY_TO_RESOURCE_TYPE, ["nonexistent"])
    assert value == "other"
    assert source is Source.LOOKUP_FALLBACK
