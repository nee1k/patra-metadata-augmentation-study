"""NCAR GDEX (Geoscience Data Exchange) source adapter.

**Unverified against a live response** -- there is no network egress in the
environment this was written in (see CODE.md). Two stages:

1. Discovery. The AI-Ready dataset listing lives behind
   `{search_url}?q=&filter-match-all.tags={tag}` (config.gdex.search_url /
   search_tag), a Django Globus Portal Framework page over Globus Search that
   serves HTML, not a JSON API -- the underlying Globus Search index UUID is
   not public. This harvests `d\\d{6}` dataset ids out of that markup,
   following a "next" pagination link when present. If the page structure
   has shifted and zero ids come back, it raises rather than silently
   returning an empty corpus, and callers can fall back to
   `data/gdex_ai_ready.json` (the 16 ids transcribed from corpus.md).

2. Per-dataset metadata, via the documented GDEX API
   (github.com/NCAR/gdex-api-client): `GET /api/metadata/{dsid}` for the
   primary record, `GET /api/summary/{dsid}` merged in for title/access
   info, and the dataset landing page `/datasets/{dsid}/` standing in for
   the "README" text HF supplies. This is consistent with the paper's low
   GDEX per-field accuracy on `size`/`rights`/`subject`/`format`: that
   metadata endpoint is parameter- and format-centric, so those fields are
   thin there and fall through to LLM inference.

Field-path mapping lives in one place (_METADATA_FIELD_MAP below) so a fix
against a real response is a one-place edit.
"""

from __future__ import annotations

import json
import re
from importlib import resources
from typing import Any

import requests

from ..config import GDEXConfig
from .base import SourceRecord

_DATASET_ID_RE = re.compile(r"/datasets/(d\d{6})/")
_NEXT_LINK_RE = re.compile(r'href="([^"]+)"[^>]*>\s*(?:Next|next|&raquo;)')

# Where each SourceRecord field is expected to live in the GDEX API
# responses, per the client documented at github.com/NCAR/gdex-api-client.
# Adjust here if a live response disagrees.
_METADATA_FIELD_MAP = {
    "title": ("summary", "title"),
    "description": ("metadata", "summary"),
    "keywords": ("metadata", "keywords"),
}


class GDEXSource:
    def __init__(self, config: GDEXConfig | None = None):
        self.config = config or GDEXConfig()
        self._session = requests.Session()

    # -- discovery -----------------------------------------------------------

    def discover_ai_ready_ids(self, *, max_pages: int = 20) -> list[str]:
        ids: list[str] = []
        seen_pages: set[str] = set()
        url = f"{self.config.search_url}?q=&filter-match-all.tags={self.config.search_tag}"

        for _ in range(max_pages):
            if url in seen_pages:
                break
            seen_pages.add(url)
            resp = self._session.get(url, timeout=self.config.request_timeout)
            resp.raise_for_status()
            html = resp.text

            for match in _DATASET_ID_RE.finditer(html):
                if match.group(1) not in ids:
                    ids.append(match.group(1))

            next_match = _NEXT_LINK_RE.search(html)
            if not next_match:
                break
            url = requests.compat.urljoin(url, next_match.group(1))

        if not ids:
            raise RuntimeError(
                "GDEX discovery scrape returned zero dataset ids -- the search "
                "portal's markup has likely changed. Use "
                "fallback_ai_ready_ids() or pass explicit ids instead of "
                "trusting an empty corpus."
            )
        return ids

    @staticmethod
    def fallback_ai_ready_ids() -> list[dict[str, str]]:
        """The 16 ids from corpus.md, shipped as data/gdex_ai_ready.json."""
        raw = resources.files("patra_augment.data").joinpath("gdex_ai_ready.json").read_text()
        return json.loads(raw)["datasets"]

    # -- per-dataset metadata --------------------------------------------------

    def get_metadata(self, dsid: str) -> dict[str, Any]:
        url = f"{self.config.api_base}/api/metadata/{dsid}"
        resp = self._session.get(url, timeout=self.config.request_timeout)
        resp.raise_for_status()
        return resp.json()

    def get_summary(self, dsid: str) -> dict[str, Any]:
        url = f"{self.config.api_base}/api/summary/{dsid}"
        resp = self._session.get(url, timeout=self.config.request_timeout)
        resp.raise_for_status()
        return resp.json()

    def get_landing_page_text(self, dsid: str) -> str:
        url = f"{self.config.api_base}/datasets/{dsid}/"
        resp = self._session.get(url, timeout=self.config.request_timeout)
        if resp.status_code != 200:
            return ""
        return resp.text

    def source_url(self, dsid: str) -> str:
        return f"{self.config.api_base}/datasets/{dsid}/"

    def fetch_record(self, dsid: str) -> SourceRecord:
        metadata = self.get_metadata(dsid)
        summary = self.get_summary(dsid)
        landing_page = self.get_landing_page_text(dsid)
        api_json = {"metadata": metadata, "summary": summary}
        return SourceRecord(
            record_id=dsid,
            api_json=api_json,
            readme=landing_page,
            source_url=self.source_url(dsid),
            kind="dataset",
        )

    def fetch_corpus(self, *, use_fallback_on_empty_discovery: bool = True) -> list[SourceRecord]:
        try:
            ids = self.discover_ai_ready_ids()
        except RuntimeError:
            if not use_fallback_on_empty_discovery:
                raise
            ids = [entry["id"] for entry in self.fallback_ai_ready_ids()]
        return [self.fetch_record(dsid) for dsid in ids]
