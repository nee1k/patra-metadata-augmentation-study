"""Target schemas for the Patra model card and the datasheet (DataCite-aligned
dataset card), reconstructed from the paper and the companion docs.

**This module is a reconstruction, not an archived schema.** The paper and
`methods.md`/`prompts.md`/`aggregate-results.md` name specific fields
(`short_description`, `ai_model_model_type`, `foundational_model`,
`citation`, `input_data`, `subjects`, `publisher`, `resource_type_general`,
`format`, ...) and pin exact counts (31 static / 22 augmentable model-card
fields = 14 top-level + 8 `ai_model.*`; 12 augmentable datasheet fields).
Every named field is placed exactly where the docs describe it; the
remaining slots are filled with the direct-copy fields (`name`, `version`,
`author`, ...) needed to reach those counts, since the full Patra schema was
never published here. See CODE.md.

Each `FieldSpec.source` is the *deterministic* extraction source used by
pass 1 (extract/pass1.py); `confidence.py` derives the field's confidence
from that source rather than a call site hard-coding a number, which is
what makes Table I auditable in code.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field

from .confidence import Source

# ---------------------------------------------------------------------------
# Enums referenced by prompts.md and the M1 prompt's "Schema notes".
# ---------------------------------------------------------------------------

# prompts.md M2/M3: "ai_model_framework must be one of: sklearn, tensorflow,
# pytorch, other"
AI_MODEL_FRAMEWORK_ENUM = ("sklearn", "tensorflow", "pytorch", "other")

# prompts.md M2/M3: "ai_model_model_type must be one of: cnn, decision_tree,
# dnn, rnn, svm, kmeans, llm, random_forest, lstm, gnn, other"
AI_MODEL_MODEL_TYPE_ENUM = (
    "cnn", "decision_tree", "dnn", "rnn", "svm", "kmeans", "llm",
    "random_forest", "lstm", "gnn", "other",
)

# prompts.md M1: "input_type must be one of: Image, Text, Audio, Tabular,
# Multimodal, Video"
INPUT_TYPE_ENUM = ("Image", "Text", "Audio", "Tabular", "Multimodal", "Video")

# Not named verbatim anywhere in the docs -- "category" is only described as
# "must be one of the allowed enum values" / "{category_enum}". Reconstructed
# from the HF pipeline_tag categories the paper's task_categories/pipeline_tag
# lookup (extract/lookups.py) would plausibly resolve to.
CATEGORY_ENUM = (
    "classification", "regression", "generation", "embedding",
    "object_detection", "segmentation", "translation", "summarization",
    "question_answering", "other",
)

# DataCite 4.5 resourceTypeGeneral, restricted to the values a dataset-search
# corpus would realistically resolve to.
RESOURCE_TYPE_GENERAL_ENUM = ("Dataset", "Text", "Image", "Software", "Other")


# ---------------------------------------------------------------------------
# Field specs
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FieldSpec:
    name: str
    source: Source
    augmentable: bool
    # The key this field is addressed by in LLM prompts/responses. prompts.md
    # uses flattened underscore keys for nested ai_model fields
    # ("ai_model_framework"), never the dotted form -- so this can differ
    # from `name` for nested fields.
    llm_key: str | None = None
    source_field: str | None = None  # e.g. the HF API JSON key, or a tag prefix
    enum: tuple | None = None
    nested_under: str | None = None  # "ai_model" for ModelCard sub-fields

    def key(self) -> str:
        return self.llm_key or self.name


# --- Model card: top-level fields -------------------------------------------------

MODEL_CARD_TOP_LEVEL_FIELDS: list[FieldSpec] = [
    # Creation-time, never augmented (paper: "id, is_private, is_gated").
    FieldSpec("id", Source.DIRECT_COPY, augmentable=False, source_field="_generated"),
    FieldSpec("is_private", Source.DIRECT_COPY, augmentable=False, source_field="private"),
    FieldSpec("is_gated", Source.DIRECT_COPY, augmentable=False, source_field="gated"),
    # Runtime / eval fields, never augmented by this pipeline (paper:
    # "bias_analysis, xai_analysis, ..., inference_labels").
    FieldSpec("bias_analysis", Source.EMPTY, augmentable=False),
    FieldSpec("xai_analysis", Source.EMPTY, augmentable=False),
    FieldSpec("inference_labels", Source.EMPTY, augmentable=False),
    # Direct-copy augmentable fields.
    FieldSpec("name", Source.DIRECT_COPY, augmentable=True, source_field="id"),
    FieldSpec("version", Source.DIRECT_COPY, augmentable=True, source_field="sha"),
    FieldSpec("author", Source.DIRECT_COPY, augmentable=True, source_field="author"),
    FieldSpec("documentation", Source.DIRECT_COPY, augmentable=True, source_field="_source_url"),
    FieldSpec("license", Source.DIRECT_COPY, augmentable=True, source_field="tag:license"),
    FieldSpec("output_data", Source.README_EXTRACTION, augmentable=True, source_field="readme_section:output"),
    # README/tag-extraction augmentable fields.
    FieldSpec("short_description", Source.README_EXTRACTION, augmentable=True),
    FieldSpec("full_description", Source.README_EXTRACTION, augmentable=True),
    FieldSpec("keywords", Source.DIRECT_COPY, augmentable=True, source_field="tags"),
    FieldSpec("category", Source.LOOKUP_MATCH, augmentable=True, source_field="pipeline_tag", enum=CATEGORY_ENUM),
    FieldSpec("input_type", Source.LOOKUP_MATCH, augmentable=True, source_field="pipeline_tag", enum=INPUT_TYPE_ENUM),
    FieldSpec("foundational_model", Source.README_EXTRACTION, augmentable=True, source_field="tag:base_model"),
    # citation: excluded from LLM fill in every method (methods.md), stays
    # null rather than being hallucinated when deterministic extraction fails.
    FieldSpec("citation", Source.README_EXTRACTION, augmentable=True, source_field="bibtex"),
    FieldSpec("input_data", Source.README_EXTRACTION, augmentable=True, source_field="tag:dataset"),
]

# --- Model card: ai_model.* nested fields -----------------------------------------

MODEL_CARD_AI_MODEL_FIELDS: list[FieldSpec] = [
    # Runtime / eval, never augmented.
    FieldSpec("test_accuracy", Source.EMPTY, augmentable=False, nested_under="ai_model"),
    FieldSpec("model_structure", Source.EMPTY, augmentable=False, nested_under="ai_model"),
    FieldSpec("model_metrics", Source.EMPTY, augmentable=False, nested_under="ai_model"),
    # Augmentable.
    FieldSpec("name", Source.DIRECT_COPY, augmentable=True, llm_key="ai_model_name",
              source_field="id", nested_under="ai_model"),
    FieldSpec("version", Source.DIRECT_COPY, augmentable=True, llm_key="ai_model_version",
              source_field="sha", nested_under="ai_model"),
    FieldSpec("owner", Source.DIRECT_COPY, augmentable=True, llm_key="ai_model_owner",
              source_field="author", nested_under="ai_model"),
    FieldSpec("location", Source.DIRECT_COPY, augmentable=True, llm_key="ai_model_location",
              source_field="_source_url", nested_under="ai_model"),
    FieldSpec("description", Source.README_EXTRACTION, augmentable=True,
              llm_key="ai_model_description", nested_under="ai_model"),
    FieldSpec("license", Source.DIRECT_COPY, augmentable=True, llm_key="ai_model_license",
              source_field="tag:license", nested_under="ai_model"),
    FieldSpec("framework", Source.LOOKUP_MATCH, augmentable=True, llm_key="ai_model_framework",
              source_field="library_name", enum=AI_MODEL_FRAMEWORK_ENUM, nested_under="ai_model"),
    FieldSpec("model_type", Source.LOOKUP_MATCH, augmentable=True, llm_key="ai_model_model_type",
              source_field="pipeline_tag", enum=AI_MODEL_MODEL_TYPE_ENUM, nested_under="ai_model"),
]

MODEL_CARD_FIELDS: list[FieldSpec] = MODEL_CARD_TOP_LEVEL_FIELDS + MODEL_CARD_AI_MODEL_FIELDS

AUGMENTABLE_MODEL_CARD_FIELDS: list[FieldSpec] = [f for f in MODEL_CARD_FIELDS if f.augmentable]

# Never filled by the LLM in any method (methods.md: "Citations are never
# generated by the LLM"). Left null if arxiv:/BibTeX extraction fails.
MODEL_CARD_LLM_EXCLUDED = {"citation"}

# Algorithm 1 / methods.md production decision: the deployed M1+M3 hybrid
# only runs the M3 chain on these three inference-heavy fields.
INFERENCE_FIELDS = {"foundational_model", "ai_model_model_type", "input_data"}


# --- Datasheet (DataCite-aligned dataset card) --------------------------------------

DATASHEET_FIELDS: list[FieldSpec] = [
    FieldSpec("id", Source.DIRECT_COPY, augmentable=False, source_field="_generated"),
    # Direct-copy / citation-shape fields -- aggregate-results.md notes these
    # are "already deterministically extractable" and the LLM rarely improves
    # on them.
    FieldSpec("identifier", Source.DIRECT_COPY, augmentable=True, source_field="_source_url"),
    FieldSpec("title", Source.DIRECT_COPY, augmentable=True, source_field="id"),
    FieldSpec("creator", Source.DIRECT_COPY, augmentable=True, source_field="author"),
    FieldSpec("publisher", Source.DIRECT_COPY, augmentable=True, source_field="author"),
    FieldSpec("publication_year", Source.DIRECT_COPY, augmentable=True, source_field="createdAt"),
    FieldSpec("version", Source.DIRECT_COPY, augmentable=True, source_field="sha"),
    FieldSpec("rights", Source.DIRECT_COPY, augmentable=True, source_field="tag:license"),
    # Lookup / tag-extraction fields.
    FieldSpec("subjects", Source.DIRECT_COPY, augmentable=True, source_field="tags"),
    FieldSpec("resource_type_general", Source.LOOKUP_MATCH, augmentable=True,
              source_field="task_categories", enum=RESOURCE_TYPE_GENERAL_ENUM),
    FieldSpec("format", Source.DIRECT_COPY, augmentable=True, source_field="tag:format"),
    FieldSpec("size", Source.README_EXTRACTION, augmentable=True, source_field="readme_section:size"),
    # README-extraction fields.
    FieldSpec("description", Source.README_EXTRACTION, augmentable=True),
]

AUGMENTABLE_DATASHEET_FIELDS: list[FieldSpec] = [f for f in DATASHEET_FIELDS if f.augmentable]


def by_key(fields: list[FieldSpec]) -> dict[str, FieldSpec]:
    return {f.key(): f for f in fields}
