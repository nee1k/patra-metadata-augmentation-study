"""HuggingFace Hub source adapter.

Targets the public, unauthenticated Hub API (huggingface.co/api/{models,
datasets}) -- no token required for public repos, matching what the paper's
corpus (public HF Hub records) would have used.

Selection strategies mirror corpus.md:
  - "stratified": five most-downloaded + five sparse (<1000 downloads) per
    asset type -- the curated 20-record M1/M2/M3 comparison corpus.
  - "random": an unfiltered random sample, no popularity stratification and
    no metadata-completeness filter -- the "Random HF (unfiltered)" corpus
    in the three-corpus datasheet study. corpus.md notes the *original*
    sample's identifiers were never retained; this reproduces the sampling
    *method*, not that exact sample (see report.py's corpus-manifest output).
"""

from __future__ import annotations

import random
from typing import Any, Literal

import requests

from ..config import HuggingFaceConfig
from .base import SourceRecord

Kind = Literal["model", "dataset"]


class HuggingFaceSource:
    def __init__(self, config: HuggingFaceConfig | None = None):
        self.config = config or HuggingFaceConfig()
        self._session = requests.Session()

    # -- raw API -----------------------------------------------------------

    def _list_endpoint(self, kind: Kind) -> str:
        return f"{self.config.api_base}/api/{'models' if kind == 'model' else 'datasets'}"

    def list_summaries(
        self,
        kind: Kind,
        *,
        sort: str = "downloads",
        direction: int = -1,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        resp = self._session.get(
            self._list_endpoint(kind),
            params={"sort": sort, "direction": direction, "limit": limit, "full": "false"},
            timeout=self.config.request_timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def get_full(self, repo_id: str, kind: Kind) -> dict[str, Any]:
        url = f"{self._list_endpoint(kind)}/{repo_id}"
        resp = self._session.get(url, timeout=self.config.request_timeout)
        resp.raise_for_status()
        return resp.json()

    def get_readme(self, repo_id: str, kind: Kind) -> str:
        prefix = "" if kind == "model" else "datasets/"
        for branch in ("main", "master"):
            url = f"{self.config.api_base}/{prefix}{repo_id}/raw/{branch}/README.md"
            resp = self._session.get(url, timeout=self.config.request_timeout)
            if resp.status_code == 200:
                return resp.text
        return ""

    def source_url(self, repo_id: str, kind: Kind) -> str:
        prefix = "" if kind == "model" else "datasets/"
        return f"{self.config.api_base}/{prefix}{repo_id}"

    def fetch_record(self, repo_id: str, kind: Kind) -> SourceRecord:
        api_json = self.get_full(repo_id, kind)
        readme = self.get_readme(repo_id, kind)
        return SourceRecord(
            record_id=repo_id,
            api_json=api_json,
            readme=readme,
            source_url=self.source_url(repo_id, kind),
            kind=kind,
        )

    # -- selection strategies ------------------------------------------------

    def select_stratified(
        self,
        kind: Kind,
        *,
        n_top: int = 5,
        n_sparse: int = 5,
        sparse_threshold: int = 1000,
        candidate_pool: int = 500,
        require_readme: bool = False,
        seed: int | None = None,
    ) -> list[SourceRecord]:
        """corpus.md: "five most-downloaded and five sparse (fewer than 1,000
        downloads) per asset type." Datasheets are additionally filtered to
        repositories that expose associated metadata -- pass
        require_readme=True for that filter.
        """
        top = self.list_summaries(kind, sort="downloads", direction=-1, limit=candidate_pool)
        sparse_pool = [s for s in top if (s.get("downloads") or 0) < sparse_threshold]
        rng = random.Random(seed)
        rng.shuffle(sparse_pool)

        chosen: list[dict[str, Any]] = []
        chosen.extend(top[:n_top])
        for summary in sparse_pool:
            if len(chosen) >= n_top + n_sparse:
                break
            if summary["id"] in {c["id"] for c in chosen}:
                continue
            chosen.append(summary)

        records: list[SourceRecord] = []
        for summary in chosen:
            record = self.fetch_record(summary["id"], kind)
            if require_readme and not record.readme.strip():
                continue
            records.append(record)
        return records

    def select_random(
        self,
        kind: Kind,
        n: int,
        *,
        candidate_pool: int = 2000,
        seed: int | None = None,
    ) -> list[SourceRecord]:
        """Unfiltered random sample -- no popularity stratification, no
        metadata-completeness filter. Draws from a large, unsorted pool so
        the sample is not implicitly biased toward high- or low-traffic
        repos.
        """
        pool = self.list_summaries(kind, sort="lastModified", direction=-1, limit=candidate_pool)
        rng = random.Random(seed)
        sample = rng.sample(pool, min(n, len(pool)))
        return [self.fetch_record(s["id"], kind) for s in sample]
