"""The prompt templates, byte-identical to prompts.md, plus one
reconstruction.

Templates use `{...}` for both placeholders (`{hf_json}`) and literal JSON
braces in the "Return ONLY valid JSON" examples -- substitution here is
therefore always an explicit, ordered `.replace()` over a known placeholder
set, never `str.format`, which would choke on the literal braces.

The judge prompt is **not** one of the five archived templates -- prompts.md
opens with "we reproduce, verbatim, the five prompt templates the
augmentation methods use", and the judge is a sixth, separate call. It is
reconstructed here from what the paper and methods.md state about it:
a 0/1/2 rubric, evidence truncated to 1500 chars of API JSON and 2000 chars
of README, temperature 0.0, and one batched call per card rather than one
per field ("reduces API calls by a factor of 19 at no measurable accuracy
cost"). See CODE.md.
"""

from __future__ import annotations

M1_FILL = """You are a metadata specialist for the Patra ML model
catalog.

Given this HuggingFace model API response and README
content, fill in ONLY the missing fields listed below.
Do NOT regenerate fields that are already extracted.

## HuggingFace API response
{hf_json}
## README.md content
{readme_body}
## Fields already extracted (context only, do NOT change)
{extracted_json}
## Fields to fill (these are null, generate values)
{missing_fields_json}

## Schema notes
- "short_description" is a single sentence (<200 chars),
  NOT the same as "full_description"
- "full_description" is 2-4 sentences on the model, its
  architecture, and use cases
- "ai_model_description" is a one-sentence description of
  the model binary (can match short_description)
- "ai_model_framework", "ai_model_license", and
  "ai_model_model_type" describe the model binary
- "category" must be one of the allowed enum values
- "input_type" must be one of: Image, Text, Audio,
  Tabular, Multimodal, Video

## Rules
- Use both the HF API response and the README content
- For "short_description" write one concise sentence;
  do not copy the full_description.
- For "full_description" write 2-4 sentences; do not
  duplicate the short_description verbatim.
- If you cannot infer a value, set it null, confidence 0.0
- "keywords" should be comma-separated, NOT a JSON array
- "foundational_model" is the architecture name only
  (e.g. "ResNet-50"), not the full repo path

## Output format
Return ONLY valid JSON, no markdown fences:
{
  "augmented_fields": {
    "<field_name>": {
      "value": "<your value or null>",
      "confidence": 0.85,
      "reasoning": "<one sentence>"
    }
  }
}"""

M2_FEW_SHOT = """You are a metadata specialist for the Patra ML model
catalog.

Here are 3 examples of completed Patra model cards to
learn the format and style:

{exemplars}

Now augment this new model card. Fill in ONLY the missing
fields below, matching the style of the examples above.

## HuggingFace API response
{hf_json}
## README.md content
{readme_body}
## Fields already extracted (do NOT change these)
{extracted_json}
## Fields to fill (match the exemplar style)
{missing_fields_json}

## Schema constraints
- "category" must be one of: {category_enum}
- "ai_model_framework" must be one of: sklearn,
  tensorflow, pytorch, other
- "ai_model_model_type" must be one of: cnn,
  decision_tree, dnn, rnn, svm, kmeans, llm,
  random_forest, lstm, gnn, other

Return ONLY valid JSON:
{
  "augmented_fields": {
    "<field_name>": {
      "value": "<your value or null>",
      "confidence": 0.85,
      "reasoning": "<one sentence>"
    }
  }
}"""

M3_ANALYSIS = """You are analyzing a HuggingFace model to prepare metadata
for the Patra ML catalog.

## HuggingFace API response
{hf_json}
## README.md content
{readme_body}

Analyze this model and answer:
1. What type of model is this? (architecture family,
   task type, domain)
2. What data was it trained on?
3. What are its key capabilities?
4. What are its limitations?
5. Who created it and why?
6. Is it a fine-tune of another model? If so, which
   base model?

Write a structured analysis. Do NOT fill any catalog
fields yet -- just reason about what you know."""

M3_GENERATION = """Based on your analysis below, fill in these Patra catalog
fields.

## Your analysis
{analysis}
## Fields already extracted (do NOT change these)
{extracted_json}
## Fields to fill
{missing_fields_json}

## Schema constraints
- "category" must be one of: {category_enum}
- "ai_model_framework" must be one of: sklearn,
  tensorflow, pytorch, other
- "ai_model_model_type" must be one of: cnn,
  decision_tree, dnn, rnn, svm, kmeans, llm,
  random_forest, lstm, gnn, other

For each field, explain your reasoning. If you cannot
infer a value, set it to null with confidence 0.0.

Return ONLY valid JSON:
{
  "augmented_fields": {
    "<field_name>": {
      "value": "<your value or null>",
      "confidence": 0.85,
      "reasoning": "<one sentence>"
    }
  }
}"""

M3_VERIFICATION = """Review these augmented Patra catalog fields for internal
consistency.

## All fields (extracted + generated)
{all_fields_json}

Check:
1. Does category match input_type? (e.g.
   "classification" + "Image" = OK,
   "classification" + "Audio" = check)
2. Does ai_model_model_type match foundational_model?
   (e.g. "llm" + "Llama" = OK, "cnn" + "BERT" = wrong)
3. Does the description reflect category and input_type?
4. Are there any contradictions between fields?

Return ONLY valid JSON:
{
  "corrections": [
    {"field": "<field_name>", "old_value": "<current>",
     "new_value": "<corrected>", "reason": "<why>"}
  ],
  "consistent": true/false
}"""

# --- Reconstructed judge prompt (not archived in prompts.md) -----------------

EVIDENCE_TRUNCATE_API_JSON_CHARS = 1500
EVIDENCE_TRUNCATE_README_CHARS = 2000

JUDGE_BATCHED = """You are an independent auditor scoring metadata fields
generated for the Patra ML catalog. You did NOT generate these values --
judge only whether each is well-supported by the evidence below.

## Evidence: HuggingFace API response (truncated)
{hf_json}
## Evidence: README content (truncated)
{readme_body}

## Fields to score
{fields_json}

For each field, assign a score:
- 2 = fully correct and well-supported by the evidence
- 1 = partially correct, or correct but not clearly supported
- 0 = incorrect, unsupported, or contradicted by the evidence

Return ONLY valid JSON, no markdown fences:
{
  "scores": {
    "<field_name>": {"score": 0, "reason": "<one sentence>"}
  }
}"""


def substitute(template: str, **placeholders: str) -> str:
    """Explicit, ordered .replace() substitution -- never str.format(), which
    would fail on the templates' literal JSON braces.
    """
    result = template
    for key, value in placeholders.items():
        result = result.replace("{" + key + "}", value)
    return result
