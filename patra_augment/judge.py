"""LLM-as-judge: one batched call per card scores every filled field.

methods.md: "All filled fields for a card are evaluated in one batched
call; batching the judge to one call per card rather than one per field
reduces API calls by a factor of 19 at no measurable accuracy cost." (22
fields -> 1 call is close to a 19x-22x reduction depending on how many
fields a given card has filled -- the paper's "19" is presumably the
average across the corpus.)

The judge model (Qwen3-32B, temperature 0.0) is deliberately a different
model family from the generator (Llama 4), to reduce self-enhancement bias
-- see README.md / methods.md.
"""

from __future__ import annotations

import json

from .llm.client import LiteLLMClient, extract_json_object
from .llm.prompts import (
    EVIDENCE_TRUNCATE_API_JSON_CHARS,
    EVIDENCE_TRUNCATE_README_CHARS,
    JUDGE_BATCHED,
    substitute,
)
from .provenance import FieldValue
from .sources.base import SourceRecord

FieldMap = dict[str, FieldValue]

# Rubric -> normalized accuracy score.
SCORE_MAP = {0: 0.0, 1: 0.5, 2: 1.0}


def _truncate(text: str, max_chars: int) -> str:
    return text if len(text) <= max_chars else text[:max_chars] + "\n... [truncated]"


def judge_card(
    client: LiteLLMClient,
    record: SourceRecord,
    fields: FieldMap,
    *,
    judge_model: str | None = None,
    temperature: float | None = 0.0,
) -> dict[str, float]:
    filled = {k: v.value for k, v in fields.items() if v.is_filled}
    if not filled:
        return {}

    hf_json = _truncate(
        json.dumps(record.api_json, indent=2, default=str), EVIDENCE_TRUNCATE_API_JSON_CHARS
    )
    readme_body = _truncate(record.readme, EVIDENCE_TRUNCATE_README_CHARS)

    prompt = substitute(
        JUDGE_BATCHED,
        hf_json=hf_json,
        readme_body=readme_body,
        fields_json=json.dumps(filled, indent=2),
    )

    response_text = client.chat(
        [{"role": "user", "content": prompt}],
        model=judge_model,
        temperature=temperature,
        extra={"enable_thinking": False},
    )
    response = extract_json_object(response_text)
    if not response or not isinstance(response.get("scores"), dict):
        return {}

    scores: dict[str, float] = {}
    for field, entry in response["scores"].items():
        if field not in filled or not isinstance(entry, dict):
            continue
        raw_score = entry.get("score")
        if raw_score in SCORE_MAP:
            scores[field] = SCORE_MAP[raw_score]
    return scores
