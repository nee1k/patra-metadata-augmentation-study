"""Deterministic lookup tables: pipeline_tag -> category/input_type,
library_name -> framework, task_categories -> resource_type_general.

Every lookup falls back to `"other"` (or the schema's fallback enum value)
when the source value isn't in the table, at Source.LOOKUP_FALLBACK / 0.60
confidence per aggregate-results.md's Table I ("Lookup-table fallback
(resolves to 'other')"). This fallback is what the M1 pass-2 scope targets
(schema.py / methods.py): a field the deterministic lookup could not resolve
is exactly a field worth spending an LLM call on.
"""

from __future__ import annotations

from ..confidence import Source

FALLBACK_VALUE = "other"

# HF pipeline_tag -> Patra "category". Reconstructed (see schema.py's
# CATEGORY_ENUM docstring) -- not verbatim from an archived table.
PIPELINE_TAG_TO_CATEGORY: dict[str, str] = {
    "text-classification": "classification",
    "token-classification": "classification",
    "image-classification": "classification",
    "audio-classification": "classification",
    "tabular-classification": "classification",
    "zero-shot-classification": "classification",
    "tabular-regression": "regression",
    "text-generation": "generation",
    "text2text-generation": "generation",
    "image-to-image": "generation",
    "text-to-image": "generation",
    "conversational": "generation",
    "feature-extraction": "embedding",
    "sentence-similarity": "embedding",
    "object-detection": "object_detection",
    "image-segmentation": "segmentation",
    "translation": "translation",
    "summarization": "summarization",
    "question-answering": "question_answering",
    "table-question-answering": "question_answering",
}

# HF pipeline_tag -> Patra "input_type". prompts.md's enum: Image, Text,
# Audio, Tabular, Multimodal, Video.
PIPELINE_TAG_TO_INPUT_TYPE: dict[str, str] = {
    "text-classification": "Text",
    "token-classification": "Text",
    "text-generation": "Text",
    "text2text-generation": "Text",
    "translation": "Text",
    "summarization": "Text",
    "question-answering": "Text",
    "table-question-answering": "Tabular",
    "feature-extraction": "Text",
    "sentence-similarity": "Text",
    "zero-shot-classification": "Text",
    "conversational": "Text",
    "image-classification": "Image",
    "object-detection": "Image",
    "image-segmentation": "Image",
    "image-to-image": "Image",
    "text-to-image": "Image",
    "image-to-text": "Multimodal",
    "visual-question-answering": "Multimodal",
    "audio-classification": "Audio",
    "automatic-speech-recognition": "Audio",
    "text-to-speech": "Audio",
    "tabular-classification": "Tabular",
    "tabular-regression": "Tabular",
    "video-classification": "Video",
}

# HF library_name -> ai_model_framework. prompts.md's enum: sklearn,
# tensorflow, pytorch, other.
LIBRARY_NAME_TO_FRAMEWORK: dict[str, str] = {
    "scikit-learn": "sklearn",
    "sklearn": "sklearn",
    "tensorflow": "tensorflow",
    "keras": "tensorflow",
    "tf-keras": "tensorflow",
    "pytorch": "pytorch",
    "transformers": "pytorch",
    "diffusers": "pytorch",
    "sentence-transformers": "pytorch",
    "timm": "pytorch",
}

# HF pipeline_tag -> ai_model_model_type. prompts.md's enum: cnn,
# decision_tree, dnn, rnn, svm, kmeans, llm, random_forest, lstm, gnn, other.
PIPELINE_TAG_TO_MODEL_TYPE: dict[str, str] = {
    "text-generation": "llm",
    "text2text-generation": "llm",
    "conversational": "llm",
    "image-classification": "cnn",
    "object-detection": "cnn",
    "image-segmentation": "cnn",
    "audio-classification": "cnn",
    "tabular-classification": "decision_tree",
    "tabular-regression": "random_forest",
    "feature-extraction": "dnn",
    "sentence-similarity": "dnn",
    "text-classification": "dnn",
    "token-classification": "dnn",
    "automatic-speech-recognition": "rnn",
}

# HF dataset task_categories -> DataCite resourceTypeGeneral, restricted to
# schema.py's RESOURCE_TYPE_GENERAL_ENUM.
TASK_CATEGORY_TO_RESOURCE_TYPE: dict[str, str] = {
    "image-classification": "Image",
    "image-segmentation": "Image",
    "object-detection": "Image",
    "image-to-text": "Image",
    "text-to-image": "Image",
    "text-classification": "Text",
    "text-generation": "Text",
    "summarization": "Text",
    "translation": "Text",
    "question-answering": "Text",
}


def lookup(table: dict[str, str], key: str | None) -> tuple[str, Source]:
    if key and key in table:
        return table[key], Source.LOOKUP_MATCH
    return FALLBACK_VALUE, Source.LOOKUP_FALLBACK


def lookup_any(table: dict[str, str], keys: list[str]) -> tuple[str, Source]:
    """First matching key wins (used for multi-valued fields like
    task_categories); falls back to "other" if none match.
    """
    for key in keys:
        if key in table:
            return table[key], Source.LOOKUP_MATCH
    return FALLBACK_VALUE, Source.LOOKUP_FALLBACK
