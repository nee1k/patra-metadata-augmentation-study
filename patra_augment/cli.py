"""Command-line entry point.

    patra-augment token                          mint & print a Tapis JWT
    patra-augment ping                           unauthenticated health check
    patra-augment models                         list models the proxy serves
    patra-augment fetch-corpus --kind ... --strategy ...
    patra-augment augment --corpus ... --method {M1,M2,M3,deployed}
    patra-augment judge --augmented ...
    patra-augment report --run ...

The live subcommands (everything except a corpus fetch against a
locally-cached fixture) need network egress to huggingface.co / gdex.ucar.edu
/ litellm.pods.tacc.tapis.io and, for augment/judge, Tapis credentials --
none of which are available in the environment this was written in. See
CODE.md for the exact commands to run this end to end.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import load_config
from .extract.pass1 import extract_datasheet, extract_model_card
from .judge import judge_card
from .llm.client import LiteLLMClient
from .llm.methods import load_exemplars, run_deployed, run_m1, run_m2, run_m3
from .llm.tapis_auth import TapisTokenManager
from .metrics import aggregate_cards, card_metrics
from .provenance import FieldValue
from .report import (
    new_run_id,
    render_corpus_manifest,
    render_gdex_manifest,
    render_method_comparison_table,
    render_trust_tier_table,
    write_text,
)
from .schema import (
    AUGMENTABLE_DATASHEET_FIELDS,
    AUGMENTABLE_MODEL_CARD_FIELDS,
    CATEGORY_ENUM,
    INFERENCE_FIELDS,
    MODEL_CARD_LLM_EXCLUDED,
    by_key,
)
from .sources.base import SourceRecord
from .sources.gdex import GDEXSource
from .sources.huggingface import HuggingFaceSource


def _client(config, *, need_auth: bool = True) -> LiteLLMClient:
    if config.litellm.auth_header.lower() == "x-tapis-token":
        token_manager = TapisTokenManager(config.tapis) if need_auth else None
        return LiteLLMClient(config.litellm, token_manager=token_manager)
    import os

    static_key = os.environ.get("PATRA_LITELLM_API_KEY")
    return LiteLLMClient(config.litellm, static_api_key=static_key)


def cmd_token(args: argparse.Namespace) -> int:
    config = load_config()
    manager = TapisTokenManager(config.tapis)
    print(manager.token)
    return 0


def cmd_ping(args: argparse.Namespace) -> int:
    config = load_config()
    client = _client(config, need_auth=False)
    ok = client.health_liveliness()
    print("ok" if ok else "unreachable")
    return 0 if ok else 1


def cmd_models(args: argparse.Namespace) -> int:
    config = load_config()
    client = _client(config)
    for model_id in client.list_models():
        print(model_id)
    return 0


def cmd_fetch_corpus(args: argparse.Namespace) -> int:
    config = load_config()
    run_id = new_run_id()

    if args.kind == "gdex":
        source = GDEXSource(config.gdex)
        records = source.fetch_corpus()
        entries = [{"id": r.record_id, "title": "", "volume": "—"} for r in records]
        manifest = render_gdex_manifest(entries)
    else:
        hf_kind = "model" if args.kind == "models" else "dataset"
        source = HuggingFaceSource(config.huggingface)
        if args.strategy == "stratified":
            records = source.select_stratified(
                hf_kind, n_top=args.n_top, n_sparse=args.n_sparse,
                require_readme=(hf_kind == "dataset"), seed=args.seed,
            )
        else:
            records = source.select_random(hf_kind, args.n, seed=args.seed)
        downloads = {r.record_id: r.api_json.get("downloads", 0) or 0 for r in records}
        note = (
            f"Selection: kind={hf_kind}, strategy={args.strategy}, seed={args.seed}, "
            f"fetched at run {run_id}. This is a fresh draw, not the archived sample in "
            f"corpus.md -- see corpus.md's 'manifest pending' note."
        )
        manifest = render_corpus_manifest(
            records, title=f"HuggingFace {hf_kind} corpus", selection_note=note, downloads=downloads
        )

    corpus_path = Path(config.corpus_dir) / f"{args.kind}.jsonl"
    corpus_path.parent.mkdir(parents=True, exist_ok=True)
    with corpus_path.open("w") as f:
        for record in records:
            f.write(json.dumps(record.to_dict(), default=str) + "\n")

    write_text(config.results_dir, run_id, "corpus-manifest.md", manifest)
    print(f"Wrote {len(records)} records to {corpus_path}")
    print(f"Manifest: {config.results_dir}/{run_id}/corpus-manifest.md")
    return 0


def _load_corpus(path: str) -> list[SourceRecord]:
    records = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(SourceRecord.from_dict(json.loads(line)))
    return records


def cmd_augment(args: argparse.Namespace) -> int:
    config = load_config()
    client = _client(config)
    records = _load_corpus(args.corpus)

    is_model_card = args.kind == "model"
    field_specs = by_key(AUGMENTABLE_MODEL_CARD_FIELDS if is_model_card else AUGMENTABLE_DATASHEET_FIELDS)
    excluded = MODEL_CARD_LLM_EXCLUDED if is_model_card else set()
    exemplars_text = load_exemplars(config.exemplars_dir) if args.method == "M2" else ""

    run_id = new_run_id()
    out_path = Path(config.results_dir) / run_id / "augmented.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    total_calls = 0
    with out_path.open("w") as out:
        for record in records:
            pass1 = extract_model_card(record) if is_model_card else extract_datasheet(record)

            if args.method == "M1":
                result, calls = run_m1(client, record, pass1, field_specs, excluded)
            elif args.method == "M2":
                result, calls = run_m2(
                    client, record, pass1, excluded,
                    exemplars_text=exemplars_text, category_enum=CATEGORY_ENUM,
                )
            elif args.method == "M3":
                result, calls = run_m3(client, record, pass1, excluded, category_enum=CATEGORY_ENUM)
            elif args.method == "deployed":
                result, calls = run_deployed(
                    client, record, pass1, field_specs, excluded,
                    inference_fields=frozenset(INFERENCE_FIELDS), category_enum=CATEGORY_ENUM,
                )
            else:
                raise ValueError(f"Unknown method: {args.method}")

            total_calls += calls
            out.write(json.dumps({
                "record_id": record.record_id,
                "source": record.to_dict(),
                "method": args.method,
                "fields": {k: v.to_dict() for k, v in result.items()},
            }) + "\n")

    print(f"Augmented {len(records)} records ({total_calls} LLM calls) -> {out_path}")
    return 0


def cmd_judge(args: argparse.Namespace) -> int:
    config = load_config()
    client = _client(config)

    out_path = Path(args.augmented).parent / "judged.jsonl"
    with open(args.augmented) as f, out_path.open("w") as out:
        for line in f:
            row = json.loads(line)
            record = SourceRecord.from_dict(row["source"])
            fields = {k: FieldValue.from_dict(v) for k, v in row["fields"].items()}
            scores = judge_card(client, record, fields, judge_model=config.litellm.judge_model)
            out.write(json.dumps({"record_id": row["record_id"], "scores": scores}) + "\n")

    print(f"Judged -> {out_path}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    run_dir = Path(args.run)
    augmented_path = run_dir / "augmented.jsonl"
    judged_path = run_dir / "judged.jsonl"

    scores_by_id: dict[str, dict[str, float]] = {}
    if judged_path.exists():
        with judged_path.open() as f:
            for line in f:
                row = json.loads(line)
                scores_by_id[row["record_id"]] = row["scores"]

    cards = []
    with augmented_path.open() as f:
        for line in f:
            row = json.loads(line)
            fields = {k: FieldValue.from_dict(v) for k, v in row["fields"].items()}
            scores = scores_by_id.get(row["record_id"], {})
            cards.append(card_metrics(row["record_id"], fields, scores))

    agg = aggregate_cards(cards)
    method = json.loads(augmented_path.read_text().splitlines()[0])["method"] if cards else "?"
    table = render_method_comparison_table({method: agg}, card_kind="MC")
    tiers = render_trust_tier_table(agg, label=f"Trust-Tier Distribution ({method})")

    content = f"# Run report: {run_dir.name}\n\n{table}\n\n{tiers}\n"
    out_path = run_dir / "report.md"
    out_path.write_text(content)
    print(f"Wrote {out_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="patra-augment")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("token", help="Mint and print a Tapis JWT").set_defaults(func=cmd_token)
    sub.add_parser("ping", help="Unauthenticated LiteLLM health check").set_defaults(func=cmd_ping)
    sub.add_parser("models", help="List models the LiteLLM proxy serves").set_defaults(func=cmd_models)

    p = sub.add_parser("fetch-corpus", help="Fetch a corpus and write a manifest")
    p.add_argument("--kind", choices=["models", "datasets", "gdex"], required=True)
    p.add_argument("--strategy", choices=["stratified", "random"], default="stratified")
    p.add_argument("--n", type=int, default=10, help="Sample size for --strategy random")
    p.add_argument("--n-top", type=int, default=5)
    p.add_argument("--n-sparse", type=int, default=5)
    p.add_argument("--seed", type=int, default=None)
    p.set_defaults(func=cmd_fetch_corpus)

    p = sub.add_parser("augment", help="Run pass 1 + pass 2 over a corpus")
    p.add_argument("--corpus", required=True)
    p.add_argument("--method", choices=["M1", "M2", "M3", "deployed"], required=True)
    p.add_argument("--kind", choices=["model", "dataset"], default="model")
    p.set_defaults(func=cmd_augment)

    p = sub.add_parser("judge", help="Score an augmented corpus with the judge model")
    p.add_argument("--augmented", required=True)
    p.set_defaults(func=cmd_judge)

    p = sub.add_parser("report", help="Render metrics tables for a run")
    p.add_argument("--run", required=True)
    p.set_defaults(func=cmd_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
