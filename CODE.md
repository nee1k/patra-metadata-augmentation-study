# Reconstructed pipeline code

The rest of this repository is prose: `methods.md`, `prompts.md`,
`aggregate-results.md`, and `corpus.md` describe an evaluation but ship no
code that could run it. `patra_augment/` is a from-scratch reimplementation
of the two-pass augmentation pipeline and evaluation harness those docs
describe -- written to reproduce the *method*, not to regenerate the
published numbers.

## What this is, and isn't

- **The published figures are not reproducible from this code.**
  `aggregate-results.md`'s per-card/per-field run records were never
  retained, and `corpus.md` says as much about its own 10-record unfiltered
  HF sample ("pending addition"). This package makes no attempt at a
  drift-check against the published tables -- there's nothing to diff
  against. `aggregate-results.md` remains the historical record of the run
  that produced the paper's numbers; this code is the method that produced
  it, not a replay of it.
- **Nothing here runs end-to-end in the environment it was written in.**
  Outbound access to `huggingface.co`, `gdex.ucar.edu`, `tacc.tapis.io`, and
  `litellm.pods.tacc.tapis.io` was all blocked at the network proxy during
  development. Every module is unit-tested offline against synthetic
  fixtures (`tests/`); the live path is documented below but unexercised.
- **The five M1/M2/M3 prompt templates in `llm/prompts.py` are verbatim**
  from `prompts.md`, substituted with explicit `.replace()` (never
  `str.format`, which would choke on the templates' literal JSON braces).
  Two things prompts.md doesn't cover are reconstructed and clearly marked
  as such in `llm/prompts.py`'s docstring: the LLM-as-judge prompt (judge
  scoring isn't one of "the five... templates" prompts.md opens with), and
  the three M2 few-shot exemplar cards (`exemplars/exemplar_*.md`) -- both
  are rebuilt from what the paper and `methods.md` state about them, not
  copied from an archive.
- **The Patra model-card / datasheet schema (`schema.py`) is reconstructed
  from field counts and named fields**, not from an archived schema
  definition. Every field name and count the docs actually state (31 static
  / 22 augmentable model-card fields = 14 top-level + 8 `ai_model.*`; 12
  augmentable datasheet fields; the specific fields named in `prompts.md`
  and `methods.md`) is reproduced exactly; the remaining direct-copy fields
  needed to reach those counts are filled in plausibly. See `schema.py`'s
  module docstring for the full accounting.
- **The GDEX source adapter (`sources/gdex.py`) is unverified** -- there was
  no egress to confirm a live response shape. It targets the documented
  GDEX API (`github.com/NCAR/gdex-api-client`) and falls back to the 16
  dataset ids in `corpus.md` (shipped as `patra_augment/data/gdex_ai_ready.json`)
  if its search-portal scrape returns zero ids. This is the module most
  likely to need a field-path tweak (`sources/gdex.py`'s
  `_METADATA_FIELD_MAP`) against a real response.
- **Out of scope entirely** (per the reproducibility posture chosen for this
  reconstruction): the provenance/DDL representation layer (paper Sec. VI)
  and the sufficiency-tier definitions (Sec. VII). This package covers the
  eval harness and augmentation pipeline (Sec. II, IV) only.

## Layout

```
patra_augment/
  config.py          env-driven config: endpoints, model ids, temperatures, auth header
  schema.py           target schemas, enums, AUGMENTABLE_* field lists
  provenance.py       FieldValue -- value + confidence + source, on every field
  confidence.py       confidence-by-source table, trust tiers, ECE / calibration gap
  sources/
    base.py            SourceRecord, the common shape every adapter normalizes to
    huggingface.py      HF Hub adapter: list/get/README, stratified + random selection
    gdex.py             NCAR GDEX adapter: AI-Ready discovery + per-dataset metadata
  extract/
    tags.py, frontmatter.py, sections.py, bibtex.py, lookups.py
    pass1.py            deterministic pass 1, shared by every method
  llm/
    tapis_auth.py       Tapis v3 password-grant token minting
    client.py           LiteLLM chat client (configurable auth header) + JSON extraction
    prompts.py          the 5 templates verbatim + the reconstructed judge prompt
    methods.py           M1 / M2 / M3 / deployed pass-2 implementations
  judge.py             batched per-card LLM-as-judge
  metrics.py           completeness, confidence, accuracy, gap, ECE, trust tiers
  report.py            markdown table + corpus-manifest renderers -> results/
  cli.py               token | ping | models | fetch-corpus | augment | judge | report
tests/                 offline unit tests (see "What's verified" below)
exemplars/              3 reconstructed M2 few-shot exemplar cards
```

## Pass-2 scope per method

Recovered from `methods.md`'s method descriptions plus the completeness
figures in `aggregate-results.md` (M1 0.84 vs M2/M3 0.94 on 220 model-card
decisions). methods.md calls M1 a "classifier... invoked only when a
deterministic lookup fails" -- so M1's scope is exactly the fields with an
`enum` in their `FieldSpec` (`category`, `input_type`, `ai_model_framework`,
`ai_model_model_type` / `resource_type_general`) that are still null or
resolved to the `"other"` fallback. M2 and M3 attempt every field pass 1
left open (null, or fallback), which is why they complete more fields per
card. The deployed M1+M3 hybrid partitions the work along the same lines:
M1 keeps the classifier fields *except* the three `INFERENCE_FIELDS`
(`foundational_model`, `ai_model_model_type`, `input_data`), which the M3
chain owns instead, per its stated per-field judge accuracy there
(0.80 / 0.75 / 0.88). `citation` is excluded from every method's LLM scope
(`schema.MODEL_CARD_LLM_EXCLUDED`) -- never generated by the LLM, per
methods.md.

## What's verified (offline, in this environment)

```
pip install -r requirements.txt
python -m pytest tests/ -q
```

81 tests cover: tag-prefix / frontmatter / section / BibTeX extraction on
synthetic READMEs; every lookup table's fallback landing on `"other"` at
0.60 confidence; trust-tier boundaries at 0.85 / 0.50; the ECE formula
against the paper's published model-card figure (~0.10, from the 196
high / 3 medium / 21 unmapped tier distribution in `aggregate-results.md`);
completeness on a card with a known null count; `citation` never entering
any method's LLM scope; each method's pass-2 scope selection; defensive
JSON extraction on fenced/garbage LLM responses (parses to `None`, never
raises); the chat request builder's endpoint, configurable auth header, and
`enable_thinking` passthrough; the Tapis token response parser; GDEX id
harvesting and its fallback; and the corpus-manifest / results-table
renderers' output shape.

```
python -m patra_augment.cli --help
python -m patra_augment.cli <token|ping|models|fetch-corpus|augment|judge|report> --help
```

Every subcommand's `--help` imports and parses cleanly without network
access or credentials.

## Running the live path

Needs network egress to `huggingface.co`, `gdex.ucar.edu`, `tacc.tapis.io`,
and `litellm.pods.tacc.tapis.io`, plus Tapis credentials. **Never commit
`TAPIS_USERNAME` / `TAPIS_PASSWORD`, or a minted `TAPIS_JWT`, to this
repository** -- `.gitignore` covers `.env` for this reason, and
`llm/tapis_auth.py` never logs or persists the password. If the env vars
are unset, `patra-augment token` prompts interactively via `getpass`
instead.

```bash
export TAPIS_USERNAME=...
export TAPIS_PASSWORD=...
export PATRA_AUTH_HEADER=X-Tapis-Token   # default; the demonstrated-working header

python -m patra_augment.cli ping                                       # unauthenticated health check
python -m patra_augment.cli models                                     # confirm the judge model id

python -m patra_augment.cli fetch-corpus --kind models --strategy stratified
python -m patra_augment.cli fetch-corpus --kind datasets --strategy stratified
python -m patra_augment.cli fetch-corpus --kind datasets --strategy random --n 10
python -m patra_augment.cli fetch-corpus --kind gdex

python -m patra_augment.cli augment --corpus corpus/models.jsonl --kind model --method deployed
python -m patra_augment.cli judge --augmented results/<run-id>/augmented.jsonl
python -m patra_augment.cli report --run results/<run-id>
```

`fetch-corpus` also writes `results/<run-id>/corpus-manifest.md` in
`corpus.md`'s table format -- a fresh, documented draw with its selection
parameters recorded, not the original archived sample (which `corpus.md`
notes was never retained for the unfiltered 10-record HF corpus). It closes
that "pending addition" gap with a reproducible substitute, not a recovery
of the original.

To target the proxy's own API key instead of a Tapis JWT (per its declared
`APIKeyHeader` security scheme), set `PATRA_AUTH_HEADER=x-litellm-api-key`
and `PATRA_LITELLM_API_KEY=...` instead of the Tapis variables.

## Known discrepancies against the paper (not fixed here)

Out of scope for a code reconstruction -- `README.md`/`methods.md`/
`aggregate-results.md` are hand-maintained and intentionally untouched --
but noted for anyone reconciling this repo against the paper text:
`README.md` says "Llama 4-17B" where the paper says "Llama 4 Scout (17B
active parameters)"; this repo's datasheet field names (`subjects`,
`publisher`) differ from the paper's (`subject`, `publisher_name`); and the
per-field GDEX and model-card accuracy tables the paper cites aren't
reproduced in `aggregate-results.md`.
