"""Web arayuzu + MCP HTTP ucu: kaynaklari yonetmek ve arama yapmak icin tek sayfa."""

from __future__ import annotations

import argparse
import json
import mimetypes
import threading
from contextlib import asynccontextmanager
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .engine import detect_search_template, normalize_template, search_all, search_site
from .i18n import get_language, language_context, parse_language, t
from .server import _open_in_browser, _site_view, mcp
from .store import history, site_host, store

STATIC_DIR = Path(__file__).resolve().parent / "static"
PRESETS_FILE = Path(__file__).resolve().parent.parent / "presets.json"


def load_presets() -> list[dict[str, Any]]:
    try:
        presets = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(presets, list):
        return []
    return [preset for preset in presets if isinstance(preset, dict) and preset.get("url")]



def _localize_presets(presets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    lang = get_language()
    localized = []
    for preset in presets:
        item = dict(preset)
        if lang == "tr":
            item["notes"] = item.get("notes_tr") or item.get("notes") or ""
        else:
            item["notes"] = item.get("notes_en") or item.get("notes") or ""
        localized.append(item)
    return localized


def _request_language(request) -> str | None:
    header = request.headers.get("x-film-mcp-language") or request.headers.get("accept-language")
    if header:
        # Accept-Language can be "tr,en;q=0.8" — parse_language handles lists.
        found = parse_language(header.split(";")[0])
        if found:
            return found
    return parse_language(request.query_params.get("lang"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="film-mcp", version=__version__, lifespan=lifespan, docs_url=None, redoc_url=None)

mcp.settings.streamable_http_path = "/"
app.mount("/mcp", mcp.streamable_http_app())


@app.middleware("http")
async def language_middleware(request, call_next):
    lang = _request_language(request)
    with language_context(lang):
        return await call_next(request)




class SitePayload(BaseModel):
    name: str = Field(min_length=1)
    url: str = Field(min_length=3)
    search_template: str | None = None
    notes: str = ""
    render_js: bool | None = None


class SitePatch(BaseModel):
    name: str | None = None
    url: str | None = None
    search_template: str | None = None
    notes: str | None = None
    enabled: bool | None = None
    render_js: bool | None = None


class SearchPayload(BaseModel):
    query: str = Field(min_length=1)
    sites: list[str] | None = None
    limit_per_site: int = 6


class OpenPayload(BaseModel):
    url: str
    index: int | None = None


class TestPayload(BaseModel):
    query: str = "matrix"


def _detect_and_store(site_id: str) -> dict[str, Any]:
    site = store.get(site_id)
    detection = detect_search_template(site, force=True)
    if detection.get("template"):
        site = store.update(
            site_id,
            search_template=detection["template"],
            search_method=detection.get("method") or "GET",
            search_param=detection.get("param"),
            search_extra=detection.get("extra") or {},
            detect_confidence=detection.get("confidence"),
            detect_note=detection.get("note"),
        )
    return {"site": _site_view(site), "detection": detection}


@app.get("/api/state")
def api_state() -> dict[str, Any]:
    sites = store.list()
    presets = load_presets()
    added_hosts = {site.get("host") for site in sites}
    return {
        "version": __version__,
        "language": get_language(),
        "sites": [{**_site_view(site), "notes": site.get("notes") or "", "render_js": site.get("render_js")} for site in sites],
        "presets": [
            {**preset, "added": preset.get("host") in added_hosts or site_host(preset["url"]) in added_hosts}
            for preset in _localize_presets(presets)
        ],
        "last_search": history.load(),
        "mcp": {
            "stdio": "film-mcp",
            "http": "/mcp",
            "python": sys.executable,
            "data_file": str(store.path),
        },
    }


@app.post("/api/sites")
def api_add_site(payload: SitePayload) -> dict[str, Any]:
    try:
        template = normalize_template(payload.search_template) if payload.search_template else None
        site = store.add(
            name=payload.name,
            url=payload.url,
            search_template=template,
            notes=payload.notes or "",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if payload.render_js is not None:
        site = store.update(site["id"], render_js=payload.render_js)

    if template:
        return {"site": _site_view(site), "detection": {"template": template, "note": t("detect.manual"), "confidence": 100}}
    return _detect_and_store(site["id"])


@app.patch("/api/sites/{site_id}")
def api_patch_site(site_id: str, payload: SitePatch) -> dict[str, Any]:
    fields: dict[str, Any] = payload.model_dump(exclude_unset=True)
    if "search_template" in fields:
        raw = fields["search_template"]
        fields["search_template"] = normalize_template(raw) if raw and raw.strip() else ""
    try:
        site = store.update(site_id, **fields)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"site": _site_view(site)}


@app.delete("/api/sites/{site_id}")
def api_delete_site(site_id: str) -> dict[str, Any]:
    try:
        removed = store.delete(site_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"deleted": _site_view(removed)}


@app.post("/api/sites/{site_id}/detect")
def api_detect_site(site_id: str) -> dict[str, Any]:
    try:
        return _detect_and_store(site_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/sites/{site_id}/test")
def api_test_site(site_id: str, payload: TestPayload) -> dict[str, Any]:
    try:
        site = store.get(site_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    outcome = search_site(site, payload.query, limit=4)
    store.touch_search(site["id"], outcome.status)
    return {"test": outcome.as_dict()}


@app.post("/api/search")
def api_search(payload: SearchPayload) -> dict[str, Any]:
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail=t("err.empty_query_api"))

    if payload.sites:
        targets: list[dict[str, Any]] = []
        for reference in payload.sites:
            try:
                targets.append(store.get(reference))
            except LookupError:
                continue
    else:
        targets = store.list(enabled_only=True)

    if not targets:
        raise HTTPException(status_code=400, detail=t("err.no_targets"))

    limit = max(1, min(int(payload.limit_per_site or 6), 10))
    outcome = search_all(query, targets, limit_per_site=limit)
    history.save(query, outcome["results"])
    for item in outcome["sites"]:
        store.touch_search(item["site_id"], item["status"])
    return outcome


@app.post("/api/open")
def api_open(payload: OpenPayload) -> dict[str, Any]:
    url = (payload.url or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail=t("err.http_only"))
    opened, method = _open_in_browser(url)
    return {"opened": opened, "method": method, "url": url}


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    return {"status": "ok", "version": __version__, "language": get_language(), "sites": len(store.list())}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.exception_handler(404)
async def not_found(_request, exc):  # pragma: no cover - tarayici yolu
    if isinstance(exc, HTTPException) and exc.detail:
        return JSONResponse({"detail": exc.detail}, status_code=404)
    return JSONResponse({"detail": t("err.not_found")}, status_code=404)


mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=t("web.argparse"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8776)
    parser.add_argument("--no-open", action="store_true", help=t("web.no_open"))
    parser.add_argument(
        "--language",
        "--lang",
        dest="language",
        choices=["en", "tr"],
        default=None,
        help="Interface language: en (default) or tr",
    )
    args = parser.parse_args(argv)
    if args.language:
        import os

        os.environ["FILM_MCP_LANGUAGE"] = args.language

    url = f"http://{args.host}:{args.port}/"
    if not args.no_open:
        threading.Timer(1.2, lambda: _open_in_browser(url)).start()

    import uvicorn

    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
