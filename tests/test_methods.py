from patra_augment.extract.pass1 import extract_model_card
from patra_augment.llm.methods import all_open_scope, classifier_scope, merge_llm_response
from patra_augment.schema import (
    AUGMENTABLE_MODEL_CARD_FIELDS,
    INFERENCE_FIELDS,
    MODEL_CARD_LLM_EXCLUDED,
    by_key,
)
from patra_augment.sources.base import SourceRecord

SPARSE_RECORD = SourceRecord(
    record_id="acme/sparse-model",
    api_json={"id": "acme/sparse-model", "tags": []},
    readme="# Sparse\n",
    source_url="https://huggingface.co/acme/sparse-model",
    kind="model",
)

FIELD_SPECS = by_key(AUGMENTABLE_MODEL_CARD_FIELDS)


def _pass1():
    return extract_model_card(SPARSE_RECORD)


def test_citation_never_in_any_methods_scope():
    pass1 = _pass1()
    cls_scope = classifier_scope(pass1, FIELD_SPECS, MODEL_CARD_LLM_EXCLUDED)
    all_scope = all_open_scope(pass1, MODEL_CARD_LLM_EXCLUDED)
    assert "citation" not in cls_scope
    assert "citation" not in all_scope


def test_m1_scope_is_classifier_fields_only():
    pass1 = _pass1()
    scope = classifier_scope(pass1, FIELD_SPECS, MODEL_CARD_LLM_EXCLUDED)
    # Every field with an enum in schema.py: category, input_type,
    # ai_model_framework, ai_model_model_type.
    assert scope.keys() == {"category", "input_type", "ai_model_framework", "ai_model_model_type"}


def test_m1_scope_is_strict_subset_of_m2_m3_scope():
    pass1 = _pass1()
    cls_scope = classifier_scope(pass1, FIELD_SPECS, MODEL_CARD_LLM_EXCLUDED)
    all_scope = all_open_scope(pass1, MODEL_CARD_LLM_EXCLUDED)
    assert set(cls_scope) < set(all_scope)  # strict subset -> M1 completeness < M2/M3's


def test_deployed_m1_scope_excludes_inference_fields():
    pass1 = _pass1()
    scope = classifier_scope(
        pass1, FIELD_SPECS, MODEL_CARD_LLM_EXCLUDED, exclude_fields=frozenset(INFERENCE_FIELDS)
    )
    assert "ai_model_model_type" not in scope  # owned by M3 in the deployed hybrid
    assert scope.keys() == {"category", "input_type", "ai_model_framework"}


def test_deployed_m3_scope_is_exactly_inference_fields_still_open():
    pass1 = _pass1()
    scope = all_open_scope(pass1, MODEL_CARD_LLM_EXCLUDED, only_fields=frozenset(INFERENCE_FIELDS))
    assert scope.keys() == INFERENCE_FIELDS  # all three are null pre-augmentation on a sparse record


def test_merge_llm_response_fills_scope_fields():
    pass1 = _pass1()
    scope = {"foundational_model", "input_data"}
    response = {
        "augmented_fields": {
            "foundational_model": {"value": "ResNet-50", "confidence": 0.8, "reasoning": "r"},
            "input_data": {"value": None, "confidence": 0.0, "reasoning": "unknown"},
        }
    }
    merged = merge_llm_response(pass1, response, scope, "M1")
    assert merged["foundational_model"].value == "ResNet-50"
    assert merged["foundational_model"].source == "llm_generated"
    assert merged["foundational_model"].confidence == 0.8
    # An explicit null from the model is abstention, not a downgrade --
    # the field stays exactly as pass 1 left it.
    assert merged["input_data"].value is None
    assert merged["input_data"].source == pass1["input_data"].source


def test_merge_llm_response_none_leaves_scope_untouched():
    pass1 = _pass1()
    merged = merge_llm_response(pass1, None, {"foundational_model"}, "M1")
    assert merged["foundational_model"] == pass1["foundational_model"]


def test_merge_llm_response_ignores_garbage_augmented_fields_shape():
    pass1 = _pass1()
    merged = merge_llm_response(pass1, {"augmented_fields": "not-a-dict"}, {"foundational_model"}, "M1")
    assert merged["foundational_model"] == pass1["foundational_model"]


def test_merge_llm_response_clamps_out_of_range_confidence():
    pass1 = _pass1()
    response = {"augmented_fields": {"foundational_model": {"value": "X", "confidence": 5.0}}}
    merged = merge_llm_response(pass1, response, {"foundational_model"}, "M1")
    assert merged["foundational_model"].confidence == 1.0


def test_merge_llm_response_defaults_confidence_on_garbage_value():
    pass1 = _pass1()
    response = {"augmented_fields": {"foundational_model": {"value": "X", "confidence": "not-a-number"}}}
    merged = merge_llm_response(pass1, response, {"foundational_model"}, "M1")
    assert merged["foundational_model"].confidence == 0.5
