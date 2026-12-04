"""film-mcp: FastMCP server (search for films and other titles on registered sites)."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import webbrowser
from typing import Any

from mcp.server.fastmcp import FastMCP

from .engine import (
    detect_search_template,
    normalize_template,
    search_all,
    search_site,
)
from .i18n import get_language, localize_note, t
from .store import history, site_host, store

mcp = FastMCP("film-arama", instructions=t("mcp.instructions"))


def _json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _open_in_browser(url: str) -> tuple[bool, str]:
    try:
        if webbrowser.open(url, new=2, autoraise=True):
            return True, "webbrowser"
    except Exception:  # pragma: no cover - environment-dependent
        pass
    for command in ("xdg-open", "gio", "sensible-browser", "open"):
        path = shutil.which(command)
        if not path:
            continue
        try:
            args = [path, "open", url] if command == "gio" else [path, url]
            subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, command
        except OSError:
            continue
    return False, "not_found"


def _site_view(site: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": site["id"],
        "name": site["name"],
        "url": site["url"],
        "host": site.get("host"),
        "enabled": site.get("enabled", True),
        "search_template": site.get("search_template"),
        "detect_confidence": site.get("detect_confidence"),
        "detect_note": localize_note(site.get("detect_note")),
        "notes": site.get("notes") or "",
        "last_search_at": site.get("last_search_at"),
        "last_status": site.get("last_status"),
        "created_at": site.get("created_at"),
    }


@mcp.tool(title=t("title.site_ekle"), description=t("tool.site_ekle"))
def site_ekle(
    name: str,
    url: str,
    search_template: str | None = None,
    notes: str = "",
) -> str:
    try:
        template = normalize_template(search_template) if search_template else None
        site = store.add(name=name, url=url, search_template=template, notes=notes)
    except ValueError as exc:
        return _json({"ok": False, "error": str(exc)})

    detection: dict[str, Any] = {
        "template": template,
        "note": t("detect.manual"),
        "confidence": 100,
    }
    if not template:
        detection = detect_search_template(site, force=True)
        if detection.get("template"):
            store.update(
                site["id"],
                search_template=detection["template"],
                detect_confidence=detection.get("confidence"),
                detect_note=detection.get("note"),
            )

    current = store.get(site["id"])
    if current.get("search_template"):
        message = t("msg.saved_ready", name=current["name"])
    else:
        message = t("msg.saved_no_template", name=current["name"], note=detection.get("note"))
    return _json(
        {
            "ok": True,
            "site": _site_view(current),
            "detection": detection,
            "message": message,
        }
    )


@mcp.tool(title=t("title.siteleri_listele"), description=t("tool.siteleri_listele"))
def siteleri_listele(enabled_only: bool = False) -> str:
    sites = store.list(enabled_only=enabled_only)
    return _json(
        {
            "count": len(sites),
            "sites": [
                {
                    **_site_view(site),
                    "search_ready": bool(site.get("search_template")),
                }
                for site in sites
            ],
        }
    )


@mcp.tool(title=t("title.site_guncelle"), description=t("tool.site_guncelle"))
def site_guncelle(
    site: str,
    name: str | None = None,
    url: str | None = None,
    search_template: str | None = None,
    notes: str | None = None,
    enabled: bool | None = None,
) -> str:
    fields: dict[str, Any] = {"name": name, "url": url, "notes": notes, "enabled": enabled}
    if search_template is not None:
        fields["search_template"] = normalize_template(search_template) if search_template.strip() else ""
    try:
        updated = store.update(site, **fields)
    except (LookupError, ValueError) as exc:
        return _json({"ok": False, "error": str(exc)})

    if url and not updated.get("search_template"):
        detection = detect_search_template(updated, force=True)
        if detection.get("template"):
            updated = store.update(
                updated["id"],
                search_template=detection["template"],
                detect_confidence=detection.get("confidence"),
                detect_note=detection.get("note"),
            )
    return _json({"ok": True, "site": _site_view(updated)})


@mcp.tool(title=t("title.site_sil"), description=t("tool.site_sil"))
def site_sil(site: str) -> str:
    try:
        removed = store.delete(site)
    except LookupError as exc:
        return _json({"ok": False, "error": str(exc)})
    return _json({"ok": True, "deleted": _site_view(removed)})


@mcp.tool(title=t("title.site_test"), description=t("tool.site_test"))
def site_test(site: str, query: str = "matrix") -> str:
    try:
        target = store.get(site)
    except LookupError as exc:
        return _json({"ok": False, "error": str(exc)})
    outcome = search_site(target, query, limit=3)
    return _json({"ok": outcome.status == "ok", "test": outcome.as_dict()})


@mcp.tool(title=t("title.arama_adresi_bul"), description=t("tool.arama_adresi_bul"))
def arama_adresi_bul(site: str) -> str:
    try:
        target = store.get(site)
    except LookupError as exc:
        return _json({"ok": False, "error": str(exc)})
    detection = detect_search_template(target, force=True)
    if detection.get("template"):
        updated = store.update(
            target["id"],
            search_template=detection["template"],
            detect_confidence=detection.get("confidence"),
            detect_note=detection.get("note"),
        )
        return _json({"ok": True, "detection": detection, "site": _site_view(updated)})
    return _json({"ok": False, "detection": detection})


@mcp.tool(title=t("title.film_ara"), description=t("tool.film_ara"))
def film_ara(query: str, sites: list[str] | None = None, limit_per_site: int = 6) -> str:
    query = (query or "").strip()
    if not query:
        return t("msg.empty_query")
    limit_per_site = max(1, min(int(limit_per_site or 6), 10))

    if sites:
        targets: list[dict[str, Any]] = []
        missing: list[str] = []
        for reference in sites:
            try:
                targets.append(store.get(reference))
            except LookupError:
                missing.append(reference)
        if not targets:
            return t("msg.sites_not_found", names=", ".join(missing))
    else:
        targets = store.list(enabled_only=True)
        missing = []

    if not targets:
        return t("msg.no_sites")

    outcome = search_all(query, targets, limit_per_site=limit_per_site)
    history.save(query, outcome["results"])

    for search in outcome["sites"]:
        store.touch_search(search["site_id"], search["status"])

    lines: list[str] = []
    hit_sites = [item for item in outcome["sites"] if item["status"] == "ok"]
    lines.append(
        t(
            "msg.search_summary",
            query=query,
            count=len(targets),
            total=outcome["total"],
            ms=outcome["elapsed_ms"],
        )
    )
    lines.append("")

    if not hit_sites:
        lines.append(t("msg.no_results"))
    else:
        lines.append(t("msg.results_heading"))
        for search in outcome["sites"]:
            if search["status"] != "ok":
                continue
            lines.append("")
            lines.append(
                t(
                    "msg.site_heading",
                    site=search["site"],
                    count=search["count"],
                    ms=search["elapsed_ms"],
                )
            )
            lines.append(t("msg.search_url", url=search["search_url"]))
            for item in search["results"]:
                global_index = item.get("index")
                badges = [f"`{tag}`" for tag in item.get("quality", [])]
                if item.get("year"):
                    badges.append(f"`{item['year']}`")
                if item.get("episode"):
                    badges.append(f"`{item['episode']}`")
                suffix = (" " + " ".join(badges)) if badges else ""
                lines.append(f"{global_index}. [{item['title']}]({item['url']}){suffix}")

    problems = [item for item in outcome["sites"] if item["status"] != "ok"]
    if problems:
        lines.append("")
        lines.append(t("msg.problems_heading"))
        for item in problems:
            reason = item["message"] or item["status"]
            lines.append(f"- {item['site']}: {reason}")
    if missing:
        lines.append("")
        lines.append(t("msg.missing_names", names=", ".join(missing)))
    lines.append("")
    lines.append(t("msg.open_hint"))
    return "\n".join(lines)


@mcp.tool(title=t("title.son_aramayi_goster"), description=t("tool.son_aramayi_goster"))
def son_aramayi_goster() -> str:
    snapshot = history.load()
    results = snapshot.get("results") or []
    if not results:
        return t("msg.no_last_search")
    lines = [t("msg.last_search_header", query=snapshot.get("query"), at=snapshot.get("at")), ""]
    for item in results:
        lines.append(f"{item['index']}. [{item['title']}]({item['url']}) — {item['site']}")
    return "\n".join(lines)


@mcp.tool(title=t("title.link_ac"), description=t("tool.link_ac"))
def link_ac(hedef: str | int) -> str:
    target = str(hedef).strip()
    url: str | None = None
    label: str | None = None

    if target.lower().startswith(("http://", "https://")):
        url = target
    else:
        item = history.pick(target)
        if item is None:
            return t("msg.not_in_history", target=target)
        url = item.get("url")
        label = f"{item.get('title')} — {item.get('site')}"

    if not url:
        return t("msg.no_url")

    host = site_host(url)
    opened, method = _open_in_browser(url)
    if opened:
        return _json(
            {
                "ok": True,
                "opened": True,
                "url": url,
                "host": host,
                "label": label,
                "method": method,
                "message": t("msg.opened"),
            }
        )
    return _json(
        {
            "ok": True,
            "opened": False,
            "url": url,
            "host": host,
            "label": label,
            "message": t("msg.open_failed"),
        }
    )


@mcp.tool(title=t("title.sistem_durumu"), description=t("tool.sistem_durumu"))
def sistem_durumu() -> str:
    sites = store.list()
    snapshot = history.load()
    return _json(
        {
            "server": "film-arama",
            "transport": "stdio / streamable-http",
            "language": get_language(),
            "sites": len(sites),
            "enabled": sum(1 for site in sites if site.get("enabled", True)),
            "with_search_template": sum(1 for site in sites if site.get("search_template")),
            "last_search": {
                "query": snapshot.get("query"),
                "at": snapshot.get("at"),
                "results": len(snapshot.get("results") or []),
            },
            "data_file": str(store.path),
        }
    )


@mcp.resource("film://sites")
def sites_resource() -> str:
    """Placeholder; description is set below after import-time translation."""
    return _json([_site_view(site) for site in store.list()])


sites_resource.__doc__ = t("resource.sites")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=t("mcp.argparse"))
    parser.add_argument("--transport", default="stdio", choices=["stdio", "streamable-http", "sse"])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8795)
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

    if args.transport != "stdio":
        mcp.settings.host = args.host
        mcp.settings.port = args.port
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main(sys.argv[1:])
