import pytest

from patra_augment.config import GDEXConfig
from patra_augment.sources.gdex import GDEXSource


class _FakeResponse:
    def __init__(self, status_code=200, text=""):
        self.status_code = status_code
        self.text = text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _FakeSession:
    def __init__(self, pages):
        self.pages = pages  # url -> html text
        self.requested = []

    def get(self, url, timeout=None):
        self.requested.append(url)
        if url in self.pages:  # exact match first -- prefixes can overlap
            return _FakeResponse(200, self.pages[url])
        for prefix, text in self.pages.items():
            if url.startswith(prefix):
                return _FakeResponse(200, text)
        return _FakeResponse(200, "")


SEARCH_URL = "https://gdex.ucar.edu/gsearch/dataset-search/"


def test_discover_ai_ready_ids_harvests_dataset_ids_from_markup():
    html = """
    <a href="/datasets/d010092/">CESM2 LENS</a>
    <a href="/datasets/d010096/">CMIP subset</a>
    <a href="/datasets/d010092/">duplicate link, should not repeat</a>
    """
    source = GDEXSource(GDEXConfig(search_url=SEARCH_URL))
    source._session = _FakeSession({SEARCH_URL: html})
    ids = source.discover_ai_ready_ids()
    assert ids == ["d010092", "d010096"]


def test_discover_ai_ready_ids_follows_next_link():
    page1 = '<a href="/datasets/d010092/">A</a><a href="/gsearch/dataset-search/?page=2">Next</a>'
    page2 = '<a href="/datasets/d316009/">B</a>'
    source = GDEXSource(GDEXConfig(search_url=SEARCH_URL))
    source._session = _FakeSession({
        SEARCH_URL: page1,
        "https://gdex.ucar.edu/gsearch/dataset-search/?page=2": page2,
    })
    ids = source.discover_ai_ready_ids()
    assert ids == ["d010092", "d316009"]


def test_discover_ai_ready_ids_raises_on_empty_harvest_rather_than_returning_empty_list():
    source = GDEXSource(GDEXConfig(search_url=SEARCH_URL))
    source._session = _FakeSession({SEARCH_URL: "<html>no dataset links here</html>"})
    with pytest.raises(RuntimeError):
        source.discover_ai_ready_ids()


def test_fallback_ai_ready_ids_has_sixteen_entries_from_corpus_md():
    entries = GDEXSource.fallback_ai_ready_ids()
    assert len(entries) == 16
    ids = {e["id"] for e in entries}
    assert "d010092" in ids
    assert "d916909" in ids


def test_fetch_corpus_falls_back_to_shipped_ids_when_discovery_empty(monkeypatch):
    source = GDEXSource(GDEXConfig(search_url=SEARCH_URL))
    source._session = _FakeSession({SEARCH_URL: "<html>nothing</html>"})

    fetched = []
    monkeypatch.setattr(source, "fetch_record", lambda dsid: fetched.append(dsid) or dsid)

    records = source.fetch_corpus()
    assert len(records) == 16
    assert "d010092" in fetched
