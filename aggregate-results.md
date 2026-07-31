# Aggregate Metrics

Aggregate metrics on 10 model cards (MC) and 10 datasheets (DS); the judge is
Qwen3-32B. **Bold** = best per row.

| Metric | M1 | M2 | M3 |
|---|---|---|---|
| MC Completeness | 0.84 | **0.94** | **0.94** |
| MC Confidence   | 0.81 | **0.89** | **0.89** |
| MC Accuracy     | 0.85 | **0.86** | 0.85 |
| DS Completeness | 0.91 | **0.93** | 0.87 |
| DS Confidence   | 0.81 | **0.83** | 0.77 |
| DS Accuracy     | 0.85 | 0.80 | **0.88** |

## Reading

M2 and M3 maximize completeness; M2 attains the highest model-card accuracy
and M3 the highest datasheet accuracy, while M1 matches both within a few
points at near-zero LLM cost. The three methods are close on accuracy, and the
few-shot accuracy deficit appears only on datasheets.

## Per-Field Datasheet Comparison (curated corpus)

The datasheet fields on which M1, M2, and M3 differ most, curated 10-dataset
HuggingFace corpus. **Bold** = per-field winner.

| Field | M1 | M2 | M3 | Reasoning |
|---|---|---|---|---|
| `description` | **0.80** | 0.65 | **0.80** | README text matches or beats the LLM paraphrase |
| `subjects` | **0.95** | 0.90 | **0.95** | Tag extraction leads |
| `publisher` | **0.90** | 0.83 | 0.83 | Deterministic creator/publisher wins |
| `resource_type_general` | 0.95 | 0.94 | **1.00** | CoT maps the DataCite vocabulary best |
| `format` | 0.67 | **0.69** | **0.69** | Comparable; format detection is hard |

M1 and M3 are comparable and most accurate; M3 edges ahead on
`resource_type_general`; M2 is weakest, notably on `description`, where it
paraphrases away from the source. For citation-shape fields that are already
deterministically extractable (titles, creators, BibTeX), the LLM does not
improve on the deterministic extractor and frequently paraphrases the source
incorrectly.

## Trust-Tier Distribution

Per-attribute trust distribution under the deployed M1+M3 pipeline, model
cards and the curated datasheet corpus (20-record corpus).

| Trust level | MC n | MC % | MC acc | DS n | DS % | DS acc |
|---|---|---|---|---|---|---|
| High (c ≥ 0.85) | 196 | 89.1 | 0.85 | 100 | 83.3 | 0.86 |
| Medium (0.50–0.85) | 3 | 1.4 | 0.83 | 9 | 7.5 | 0.78 |
| Low (c < 0.50) | 0 | 0.0 | — | 0 | 0.0 | — |
| Not mapped | 21 | 9.5 | — | 11 | 9.2 | — |
| **Decisions** | **220** | | | **120** | | |

## Datasheet Trust Distribution Across Three Corpora

Same M1+M3 pipeline, applied to three datasheet corpora spanning the range of
metadata quality: an unfiltered, randomly selected sample of 10 HuggingFace
datasets, the curated 10-dataset HuggingFace corpus above, and 16 NCAR GDEX
AI-Ready datasets. See [`corpus.md`](corpus.md) for corpus manifests.

| Corpus | High % | High acc | Med % | Unmapped % | Decisions |
|---|---|---|---|---|---|
| Random HF (unfiltered) | 40.0 | 0.88 | 20.0 | 40.0 | 120 |
| Curated HF | 83.3 | 0.86 | 7.5 | 9.2 | 120 |
| NCAR GDEX | 91.1 | 0.56 | 4.7 | 4.2 | 192 |

Coverage rises monotonically with source structure; accuracy holds through
the unfiltered-to-curated step and breaks only on GDEX's natively structured
source (datasheet ECE 0.35 there, vs. 0.10 on model cards). The mechanism:
confidence is assigned from the extraction source, not the value, so a
structured source can supply a well-formed value in the wrong vocabulary and
still earn the high label. Medium-tier accuracy for the random/unfiltered
corpus was not isolated as a standalone figure in the retained results and is
not reported here.

## Metric definitions

- **Completeness** — the fraction of augmentable fields that are non-null.
- **Sufficiency** — a per-card property built on the confidence labels:
  whether every field a given purpose requires is populated at high confidence
  rather than merely non-null (defined in the paper's Sufficiency and
  Reproducibility section).
- **Attribute confidence** — assigned at augmentation time from the extraction
  source, ranging from 1.00 for direct copies down to the model's self-reported
  c ∈ [0,1] for LLM-generated values and 0.00 for empty fields:

  | Extraction source | Confidence |
  |---|---|
  | Direct copy (name, author, booleans, URLs) | 1.00 |
  | Lookup-table match (`pipeline_tag` found) | 0.95 |
  | README extraction (section parsing, BibTeX) | 0.90 |
  | Lookup-table fallback (resolves to "other") | 0.60 |
  | LLM-generated (model self-reports c) | c ∈ [0,1] |
  | Empty | 0.00 |

- **Overall confidence** — the mean of the attribute confidences, with empty
  fields contributing 0.
- **Accuracy** — the mean judge score over the filled fields.
- **Calibration gap** — |OverallConf − mean(Accuracy)|; a gap above 0.05 is
  considered overconfident.
