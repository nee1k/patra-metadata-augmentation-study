from patra_augment.schema import (
    AUGMENTABLE_DATASHEET_FIELDS,
    AUGMENTABLE_MODEL_CARD_FIELDS,
    DATASHEET_FIELDS,
    INFERENCE_FIELDS,
    MODEL_CARD_AI_MODEL_FIELDS,
    MODEL_CARD_FIELDS,
    MODEL_CARD_LLM_EXCLUDED,
    MODEL_CARD_TOP_LEVEL_FIELDS,
)


def test_model_card_field_counts_match_paper():
    # "31 static fields, 22 augmentable ... 14 top-level + 8 ai_model = 22"
    assert len(MODEL_CARD_FIELDS) == 31
    assert len(AUGMENTABLE_MODEL_CARD_FIELDS) == 22
    top_level_augmentable = [f for f in MODEL_CARD_TOP_LEVEL_FIELDS if f.augmentable]
    ai_model_augmentable = [f for f in MODEL_CARD_AI_MODEL_FIELDS if f.augmentable]
    assert len(top_level_augmentable) == 14
    assert len(ai_model_augmentable) == 8


def test_model_card_ten_records_yields_220_decisions():
    assert 10 * len(AUGMENTABLE_MODEL_CARD_FIELDS) == 220


def test_datasheet_field_count_matches_paper():
    assert len(AUGMENTABLE_DATASHEET_FIELDS) == 12


def test_datasheet_ten_and_sixteen_record_corpora_match_paper():
    assert 10 * len(AUGMENTABLE_DATASHEET_FIELDS) == 120
    assert 16 * len(AUGMENTABLE_DATASHEET_FIELDS) == 192


def test_excluded_fields_are_not_augmentable():
    excluded_names = {"id", "is_private", "is_gated", "bias_analysis", "xai_analysis", "inference_labels"}
    non_augmentable_top_level = {f.name for f in MODEL_CARD_TOP_LEVEL_FIELDS if not f.augmentable}
    assert non_augmentable_top_level == excluded_names

    excluded_ai_model = {"test_accuracy", "model_structure", "model_metrics"}
    non_augmentable_ai_model = {f.name for f in MODEL_CARD_AI_MODEL_FIELDS if not f.augmentable}
    assert non_augmentable_ai_model == excluded_ai_model


def test_citation_excluded_from_llm_fill():
    assert "citation" in MODEL_CARD_LLM_EXCLUDED
    citation_field = next(f for f in DATASHEET_FIELDS if f.name in ("title", "creator"))
    assert citation_field is not None  # datasheet has citation-shape fields too, but no exclusion set


def test_inference_fields_are_the_three_named_in_methods_md():
    assert INFERENCE_FIELDS == {"foundational_model", "ai_model_model_type", "input_data"}
    field_keys = {f.key() for f in AUGMENTABLE_MODEL_CARD_FIELDS}
    assert INFERENCE_FIELDS <= field_keys
