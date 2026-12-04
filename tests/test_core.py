from __future__ import annotations

import json

import pytest

from film_mcp.engine import extract_results, normalize_template, query_tokens, build_search_url
from film_mcp.store import SearchHistory, SiteStore


SAMPLE = """
<html><body>
<nav><a href="/filmler">Filmler</a><a href="/giris">Giriş</a></nav>
<main>
  <div class="movie-card">
    <a href="/film/the-matrix-1999-1080p-izle"><img src="/p/matrix.jpg" alt="The Matrix"></a>
    <div class="title-box"><a href="/film/the-matrix-1999-1080p-izle">The Matrix 1999 1080p Türkçe Dublaj</a></div>
  </div>
  <div class="movie-card">
    <a href="/film/the-matrix-reloaded-2003-izle">The Matrix Reloaded 2003 720p</a>
  </div>
  <div class="movie-card">
    <a href="/film/baska-bir-film">Başka Bir Film</a>
  </div>
  <footer><a href="/iletisim">İletişim</a></footer>
</main>
</body></html>
"""


def test_extract_results_ranks_matching_titles():
    results = extract_results(SAMPLE, "https://ornek.com/arama?q=matrix", "matrix", limit=5)
    assert len(results) == 2
    assert results[0]["title"].startswith("The Matrix")
    assert all("matrix" in result["url"] for result in results)
    assert results[0]["quality"]
    assert results[0]["year"] == "1999"


def test_extract_results_ignores_navigation_and_unrelated():
    results = extract_results(SAMPLE, "https://ornek.com/arama?q=matrix", "matrix", limit=5)
    urls = [result["url"] for result in results]
    assert not any("/iletisim" in url or "/giris" in url or "/filmler" in url for url in urls)
    assert not any("baska-bir-film" in url for url in urls)


def test_extract_results_without_match_returns_empty():
    assert extract_results(SAMPLE, "https://ornek.com/arama", "dune", limit=5) == []


def test_query_tokens_drops_stopwords_and_folds_turkish():
    assert query_tokens("Kış Uykusu filmini izle") == ["kis", "uykusu"]
    assert query_tokens("The Matrix") == ["matrix"]


def test_template_validation():
    assert build_search_url("https://a.com/ara?q={query}", "the matrix") == "https://a.com/ara?q=the+matrix"
    assert normalize_template("https://a.com/ara?q=%s") == "https://a.com/ara?q={query}"
    with pytest.raises(ValueError):
        normalize_template("https://a.com/ara")


def test_store_crud(tmp_path):
    store = SiteStore(tmp_path / "sites.json")
    site = store.add("FilmKey", "filmkey.org", search_template="https://filmkey.org/ara?q={query}")
    assert site["host"] == "filmkey.org"
    assert site["url"] == "https://filmkey.org"
    assert len(store.list()) == 1

    with pytest.raises(ValueError):
        store.add("filmkey", "https://baska.com")

    updated = store.update("filmkey", name="FilmKey 2", notes="deneme")
    assert updated["name"] == "FilmKey 2"
    assert updated["slug"] == "filmkey-2"
    assert updated["notes"] == "deneme"

    store.update("FilmKey 2", enabled=False)
    assert store.list(enabled_only=True) == []

    store.delete("FilmKey 2")
    assert store.list() == []
    with pytest.raises(LookupError):
        store.get("FilmKey 2")


def test_store_persists_across_instances(tmp_path):
    path = tmp_path / "sites.json"
    SiteStore(path).add("A", "https://a.com", search_template="https://a.com/?s={query}")
    assert [site["name"] for site in SiteStore(path).list()] == ["A"]
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 1


def test_history_roundtrip(tmp_path):
    history = SearchHistory(tmp_path / "last.json")
    history.save("matrix", [{"index": 1, "site": "A", "title": "The Matrix", "url": "https://a.com/1"}])
    assert history.load()["query"] == "matrix"
    assert history.pick("#1")["url"] == "https://a.com/1"
    assert history.pick("2") is None


def test_web_api_flow(tmp_path, monkeypatch):
    import film_mcp.store as store_module

    monkeypatch.setenv("FILM_MCP_DATA", str(tmp_path))
    monkeypatch.setattr(store_module, "DATA_DIR", tmp_path)
    monkeypatch.setattr(store_module.store, "path", tmp_path / "sites.json")
    monkeypatch.setattr(store_module.history, "path", tmp_path / "last_search.json")

    from fastapi.testclient import TestClient

    from film_mcp.web import app

    client = TestClient(app)
    assert client.get("/api/health").json()["status"] == "ok"

    created = client.post(
        "/api/sites",
        json={
            "name": "Deneme",
            "url": "https://ornek.test",
            "search_template": "https://ornek.test/ara?q={query}",
        },
    )
    assert created.status_code == 200
    site_id = created.json()["site"]["id"]

    state = client.get("/api/state").json()
    assert [site["name"] for site in state["sites"]] == ["Deneme"]
    assert state["sites"][0]["search_template"] == "https://ornek.test/ara?q={query}"

    patched = client.patch(f"/api/sites/{site_id}", json={"enabled": False})
    assert patched.json()["site"]["enabled"] is False

    assert client.delete(f"/api/sites/{site_id}").status_code == 200
    assert client.get("/api/state").json()["sites"] == []
