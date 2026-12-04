from __future__ import annotations

from film_mcp.i18n import get_language, language_context, parse_language, t
from film_mcp.store import SiteStore


def test_parse_language_accepts_locales_and_lists():
    assert parse_language("tr") == "tr"
    assert parse_language("TR_tr.UTF-8") == "tr"
    assert parse_language("en-US") == "en"
    assert parse_language("tr:en_US:en") == "tr"
    assert parse_language("fr_FR") is None
    assert parse_language("") is None


def test_english_is_default(monkeypatch):
    monkeypatch.delenv("FILM_MCP_LANGUAGE", raising=False)
    monkeypatch.delenv("LANGUAGE", raising=False)
    monkeypatch.setenv("LANG", "C.UTF-8")
    assert get_language() == "en"
    assert "cannot be empty" in t("err.empty_name")


def test_turkish_via_env_and_context(monkeypatch):
    monkeypatch.setenv("FILM_MCP_LANGUAGE", "tr")
    assert get_language() == "tr"
    assert "boş olamaz" in t("err.empty_name")
    with language_context("en"):
        assert get_language() == "en"
        assert "cannot be empty" in t("err.empty_name")
    assert get_language() == "tr"


def test_store_errors_follow_language(tmp_path, monkeypatch):
    monkeypatch.delenv("FILM_MCP_LANGUAGE", raising=False)
    store = SiteStore(tmp_path / "sites.json")
    with language_context("en"):
        try:
            store.add("", "https://example.com")
        except ValueError as exc:
            assert "cannot be empty" in str(exc)
        else:
            raise AssertionError("expected ValueError")
    with language_context("tr"):
        try:
            store.add("", "https://example.com")
        except ValueError as exc:
            assert "boş olamaz" in str(exc)
        else:
            raise AssertionError("expected ValueError")


def test_imports_in_both_languages(monkeypatch):
    monkeypatch.setenv("FILM_MCP_LANGUAGE", "en")
    import film_mcp.server as server
    import film_mcp.web as web

    assert callable(server.main)
    assert web.app.title == "film-mcp"
    with language_context("tr"):
        assert "Film ve içerik" in __import__("film_mcp.i18n", fromlist=["t"]).t("mcp.instructions")
    with language_context("en"):
        assert "Film and content" in __import__("film_mcp.i18n", fromlist=["t"]).t("mcp.instructions")
