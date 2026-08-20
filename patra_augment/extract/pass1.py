"""Deterministic pass 1: tag-prefix extraction, README frontmatter/section
parsing, and lookup tables, run over a SourceRecord to produce a
`dict[field_key, FieldValue]` for every field in a schema.

This is the shared first pass every method (M1/M2/M3/deployed) builds on --
methods.md: "All three share the deterministic first pass and differ only
in the second, LLM-based pass." Pass 2 (llm/methods.py) only ever touches
fields this pass left as `Source.EMPTY` (value is None).
"""

from __future__ import annotations

from ..confidence import Source, confidence_for_source
from ..provenance import FieldValue
from ..schema import (
    AUGMENTABLE_DATASHEET_FIELDS,
    AUGMENTABLE_MODEL_CARD_FIELDS,
    FieldSpec,
)
from ..sources.base import SourceRecord
from . import lookups
from .bibtex import extract_citation
from .frontmatter import body_without_frontmatter, parse_frontmatter
from .sections import find_section, leading_paragraph
from .tags import base_models, datasets, formats, license_tag, task_categories


def _value(
    field: FieldSpec,
    value,
    source: Source,
    source_field: str | None = None,
    reasoning: str | None = None,
) -> FieldValue:
    if value is None or (isinstance(value, str) and not value.strip()):
        source = Source.EMPTY
        value = None
    confidence = confidence_for_source(source)
    return FieldValue(
        field=field.key(),
        value=value,
        confidence=confidence,
        source=source.value,
        method="pass1",
        source_field=source_field or field.source_field,
        reasoning=reasoning,
    )


def _first_sentence(text: str, max_chars: int = 200) -> str:
    text = " ".join(text.split())
    for terminator in (". ", ".\n"):
        idx = text.find(terminator)
        if 0 < idx < max_chars:
            return text[: idx + 1]
    return text[:max_chars].rstrip()


class _Context:
    def __init__(self, record: SourceRecord):
        self.record = record
        self.tags: list[str] = record.api_json.get("tags", []) or []
        self.frontmatter = parse_frontmatter(record.readme)
        self.body = body_without_frontmatter(record.readme)


def extract_model_card(record: SourceRecord) -> dict[str, FieldValue]:
    ctx = _Context(record)
    api = record.api_json
    fields = {f.key(): f for f in AUGMENTABLE_MODEL_CARD_FIELDS}
    out: dict[str, FieldValue] = {}

    repo_owner = record.record_id.split("/")[0] if "/" in record.record_id else None
    author = api.get("author") or repo_owner
    license_value = license_tag(ctx.tags) or ctx.frontmatter.get("license")
    description_section = find_section(ctx.body, "description") or leading_paragraph(ctx.body)

    out["name"] = _value(fields["name"], api.get("id") or record.record_id, Source.DIRECT_COPY)
    out["version"] = _value(fields["version"], api.get("sha"), Source.DIRECT_COPY)
    out["author"] = _value(fields["author"], author, Source.DIRECT_COPY)
    out["documentation"] = _value(fields["documentation"], record.source_url, Source.DIRECT_COPY)
    out["license"] = _value(fields["license"], license_value, Source.DIRECT_COPY)
    out["output_data"] = _value(
        fields["output_data"], find_section(ctx.body, "output"), Source.README_EXTRACTION
    )
    out["short_description"] = _value(
        fields["short_description"],
        _first_sentence(description_section) if description_section else None,
        Source.README_EXTRACTION,
    )
    out["full_description"] = _value(
        fields["full_description"], description_section, Source.README_EXTRACTION
    )
    keywords = ", ".join(ctx.tags) if ctx.tags else None
    out["keywords"] = _value(fields["keywords"], keywords, Source.DIRECT_COPY, source_field="tags")

    category, cat_source = lookups.lookup(
        lookups.PIPELINE_TAG_TO_CATEGORY, api.get("pipeline_tag")
    )
    out["category"] = _value(fields["category"], category, cat_source, source_field="pipeline_tag")

    input_type, it_source = lookups.lookup(
        lookups.PIPELINE_TAG_TO_INPUT_TYPE, api.get("pipeline_tag")
    )
    out["input_type"] = _value(fields["input_type"], input_type, it_source, source_field="pipeline_tag")

    bases = base_models(ctx.tags)
    out["foundational_model"] = _value(
        fields["foundational_model"], bases[0] if bases else None, Source.README_EXTRACTION,
        source_field="tag:base_model",
    )

    citation, citation_source_field = extract_citation(record.readme, ctx.tags)
    out["citation"] = _value(
        fields["citation"], citation, Source.README_EXTRACTION,
        source_field=citation_source_field or "bibtex",
    )

    ds = datasets(ctx.tags)
    out["input_data"] = _value(
        fields["input_data"], ", ".join(ds) if ds else None, Source.README_EXTRACTION,
        source_field="tag:dataset",
    )

    # ai_model.* nested fields
    out["ai_model_name"] = _value(fields["ai_model_name"], api.get("id") or record.record_id, Source.DIRECT_COPY)
    out["ai_model_version"] = _value(fields["ai_model_version"], api.get("sha"), Source.DIRECT_COPY)
    out["ai_model_owner"] = _value(fields["ai_model_owner"], author, Source.DIRECT_COPY)
    out["ai_model_location"] = _value(fields["ai_model_location"], record.source_url, Source.DIRECT_COPY)
    out["ai_model_description"] = _value(
        fields["ai_model_description"],
        _first_sentence(description_section) if description_section else None,
        Source.README_EXTRACTION,
    )
    out["ai_model_license"] = _value(fields["ai_model_license"], license_value, Source.DIRECT_COPY)

    framework, fw_source = lookups.lookup(
        lookups.LIBRARY_NAME_TO_FRAMEWORK, api.get("library_name")
    )
    out["ai_model_framework"] = _value(
        fields["ai_model_framework"], framework, fw_source, source_field="library_name"
    )

    model_type, mt_source = lookups.lookup(
        lookups.PIPELINE_TAG_TO_MODEL_TYPE, api.get("pipeline_tag")
    )
    out["ai_model_model_type"] = _value(
        fields["ai_model_model_type"], model_type, mt_source, source_field="pipeline_tag"
    )

    return out


def extract_datasheet(record: SourceRecord) -> dict[str, FieldValue]:
    ctx = _Context(record)
    api = record.api_json
    fields = {f.key(): f for f in AUGMENTABLE_DATASHEET_FIELDS}
    out: dict[str, FieldValue] = {}

    repo_owner = record.record_id.split("/")[0] if "/" in record.record_id else None
    author = api.get("author") or repo_owner
    license_value = license_tag(ctx.tags) or ctx.frontmatter.get("license")

    out["identifier"] = _value(fields["identifier"], record.source_url, Source.DIRECT_COPY)
    out["title"] = _value(fields["title"], api.get("id") or record.record_id, Source.DIRECT_COPY)
    out["creator"] = _value(fields["creator"], author, Source.DIRECT_COPY)
    out["publisher"] = _value(fields["publisher"], author, Source.DIRECT_COPY)

    created_at = api.get("createdAt")
    year = created_at[:4] if isinstance(created_at, str) and len(created_at) >= 4 else None
    out["publication_year"] = _value(fields["publication_year"], year, Source.DIRECT_COPY)

    out["version"] = _value(fields["version"], api.get("sha"), Source.DIRECT_COPY)
    out["rights"] = _value(fields["rights"], license_value, Source.DIRECT_COPY)

    subjects = ", ".join(ctx.tags) if ctx.tags else None
    out["subjects"] = _value(fields["subjects"], subjects, Source.DIRECT_COPY, source_field="tags")

    task_cats = task_categories(ctx.tags)
    resource_type, rt_source = lookups.lookup_any(
        lookups.TASK_CATEGORY_TO_RESOURCE_TYPE, task_cats
    )
    if rt_source is Source.LOOKUP_FALLBACK:
        # An HF dataset repo is, by construction, a Dataset -- a more
        # informative default than the generic "other" fallback.
        resource_type = "Dataset"
    out["resource_type_general"] = _value(
        fields["resource_type_general"], resource_type, rt_source, source_field="task_categories"
    )

    fmts = formats(ctx.tags)
    out["format"] = _value(
        fields["format"], ", ".join(fmts) if fmts else None, Source.DIRECT_COPY, source_field="tag:format"
    )

    out["size"] = _value(
        fields["size"], find_section(ctx.body, "size"), Source.README_EXTRACTION
    )
    description_section = find_section(ctx.body, "description") or leading_paragraph(ctx.body)
    out["description"] = _value(
        fields["description"], description_section, Source.README_EXTRACTION
    )

    return out
