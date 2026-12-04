"""Kayitli site deposu: JSON dosyasi uzerinde thread-safe CRUD + son arama gecmisi."""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .i18n import t

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("FILM_MCP_DATA") or (PROJECT_ROOT / "data"))
SITES_FILE = DATA_DIR / "sites.json"
LAST_SEARCH_FILE = DATA_DIR / "last_search.json"

_TR_FOLD = str.maketrans(
    {
        "ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
        "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c",
        "â": "a", "î": "i", "û": "u", "é": "e", "è": "e", "ê": "e",
        "á": "a", "à": "a", "ä": "a", "å": "a", "ø": "o", "æ": "ae",
        "ñ": "n", "ó": "o", "ô": "o", "õ": "o", "ú": "u", "ý": "y", "ß": "ss",
    }
)


def fold(text: str) -> str:
    """Turkce/aksak karakterleri sadelestirip kucuk harfe indirger."""
    text = unicodedata.normalize("NFKC", text or "").translate(_TR_FOLD).casefold()
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")


def slugify(text: str) -> str:
    ascii_text = fold(text).replace("'", "").replace("\u2019", "")
    ascii_text = re.sub(r"[^a-z0-9]+", "-", ascii_text)
    return ascii_text.strip("-") or "site"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        raise ValueError(t("err.empty_url"))
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url.lstrip("/")
    return url.rstrip()


def host_of(url: str) -> str:
    match = re.match(r"^https?://([^/:?#]+)", url or "", re.I)
    return (match.group(1) if match else "").lower()


def site_host(url: str) -> str:
    return host_of(url).removeprefix("www.")


class SiteStore:
    """sites.json dosyasini tek yerde tutan basit depo."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else SITES_FILE
        self._lock = threading.RLock()

    def _load(self) -> dict[str, Any]:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            return {"version": 1, "sites": []}
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8") or "{}")
        except (json.JSONDecodeError, OSError):
            return {"version": 1, "sites": []}
        if not isinstance(raw, dict):
            return {"version": 1, "sites": []}
        raw.setdefault("sites", [])
        return raw

    def _save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data["version"] = 1
        data["updated_at"] = now_iso()
        payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), prefix=".sites-", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self.path)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)

    def list(self, enabled_only: bool = False) -> list[dict[str, Any]]:
        with self._lock:
            sites = list(self._load()["sites"])
        sites.sort(key=lambda item: (not item.get("enabled", True), fold(item.get("name", ""))))
        if enabled_only:
            return [site for site in sites if site.get("enabled", True)]
        return sites

    def _match(self, sites: Iterable[dict[str, Any]], ref: str) -> dict[str, Any] | None:
        key = (ref or "").strip()
        if not key:
            return None
        lowered = fold(key)
        for site in sites:
            if key == site.get("id") or lowered == fold(site.get("name", "")) or site.get("slug") == slugify(key):
                return site
        for site in sites:
            if site.get("id", "").startswith(key.lower()) or lowered in fold(site.get("name", "")):
                return site
        return None

    def get(self, ref: str) -> dict[str, Any]:
        match = self._match(self.list(), ref)
        if match is None:
            raise LookupError(t("err.site_not_found", ref=ref))
        return match

    def add(
        self,
        name: str,
        url: str,
        search_template: str | None = None,
        notes: str = "",
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        name = (name or "").strip()
        if not name:
            raise ValueError(t("err.empty_name"))
        url = normalize_url(url)
        with self._lock:
            data = self._load()
            if any(fold(site.get("name", "")) == fold(name) for site in data["sites"]):
                raise ValueError(t("err.site_exists", name=name))
            site = {
                "id": uuid.uuid4().hex[:10],
                "name": name,
                "slug": slugify(name),
                "url": url,
                "host": site_host(url),
                "search_template": (search_template or "").strip() or None,
                "search_method": "GET",
                "search_param": None,
                "search_extra": {},
                "render_js": None,
                "headers": headers or {},
                "notes": (notes or "").strip(),
                "enabled": True,
                "detected_at": now_iso() if search_template else None,
                "detect_confidence": 100 if search_template else None,
                "detect_note": t("detect.manual") if search_template else None,
                "created_at": now_iso(),
                "updated_at": now_iso(),
                "last_search_at": None,
                "last_status": None,
            }
            data["sites"].append(site)
            self._save(data)
            return dict(site)

    def update(self, ref: str, **fields: Any) -> dict[str, Any]:
        """Alanlari gunceller. None gecilen alanlar degismez; search_template="" temizler."""
        with self._lock:
            data = self._load()
            target = self._match(data["sites"], ref)
            if target is None:
                raise LookupError(t("err.site_not_found_short", ref=ref))

            new_name = fields.get("name")
            if new_name:
                new_name = str(new_name).strip()
                if any(
                    fold(site.get("name", "")) == fold(new_name) and site.get("id") != target["id"]
                    for site in data["sites"]
                ):
                    raise ValueError(t("err.name_taken", name=new_name))
                target["name"] = new_name
                target["slug"] = slugify(new_name)

            new_url = fields.get("url")
            if new_url:
                new_url = normalize_url(str(new_url))
                if new_url != target["url"]:
                    target["url"] = new_url
                    target["host"] = site_host(new_url)
                    target["search_template"] = None
                    target["detected_at"] = None
                    target["detect_confidence"] = None
                    target["detect_note"] = None

            if "search_template" in fields and fields["search_template"] is not None:
                template = str(fields["search_template"]).strip()
                target["search_template"] = template or None
                target["detected_at"] = now_iso() if template else None
                if "detect_confidence" not in fields:
                    target["detect_confidence"] = 100 if template else None
                if "detect_note" not in fields:
                    target["detect_note"] = t("detect.manual") if template else None
            if fields.get("search_method"):
                target["search_method"] = str(fields["search_method"]).upper()
            if "search_param" in fields and fields["search_param"] is not None:
                target["search_param"] = str(fields["search_param"])
            if fields.get("search_extra") is not None:
                target["search_extra"] = {str(k): str(v) for k, v in dict(fields["search_extra"]).items()}
            if "render_js" in fields:
                value = fields["render_js"]
                target["render_js"] = None if value is None else bool(value)
            if fields.get("detect_confidence") is not None:
                target["detect_confidence"] = fields["detect_confidence"]
            if fields.get("detect_note") is not None:
                target["detect_note"] = fields["detect_note"]
            if fields.get("notes") is not None:
                target["notes"] = str(fields["notes"]).strip()
            if fields.get("headers") is not None:
                target["headers"] = {str(key): str(value) for key, value in dict(fields["headers"]).items()}
            if fields.get("enabled") is not None:
                target["enabled"] = bool(fields["enabled"])
            if fields.get("last_search_at") is not None:
                target["last_search_at"] = fields["last_search_at"]
            if fields.get("last_status") is not None:
                target["last_status"] = fields["last_status"]

            target["updated_at"] = now_iso()
            self._save(data)
            return dict(target)

    def delete(self, ref: str) -> dict[str, Any]:
        with self._lock:
            data = self._load()
            target = self._match(data["sites"], ref)
            if target is None:
                raise LookupError(t("err.delete_not_found", ref=ref))
            data["sites"] = [site for site in data["sites"] if site.get("id") != target["id"]]
            self._save(data)
            return dict(target)

    def touch_search(self, site_id: str, status: str) -> None:
        try:
            self.update(site_id, last_search_at=now_iso(), last_status=status)
        except LookupError:
            pass


class SearchHistory:
    """Son aramanin numarali sonuclarini tutar; 'bunu ac' komutu buradan calisir."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else LAST_SEARCH_FILE
        self._lock = threading.RLock()

    def save(self, query: str, results: list[dict[str, Any]]) -> None:
        with self._lock:
            payload = {
                "query": query,
                "at": now_iso(),
                "results": [
                    {
                        "index": item.get("index"),
                        "site": item.get("site"),
                        "title": item.get("title"),
                        "url": item.get("url"),
                    }
                    for item in results[:40]
                ],
            }
            self.path.parent.mkdir(parents=True, exist_ok=True)
            try:
                self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            except OSError:
                pass

    def load(self) -> dict[str, Any]:
        with self._lock:
            if not self.path.exists():
                return {"query": None, "at": None, "results": []}
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return {"query": None, "at": None, "results": []}
            if not isinstance(data, dict):
                return {"query": None, "at": None, "results": []}
            data.setdefault("results", [])
            return data

    def pick(self, target: str | int) -> dict[str, Any] | None:
        try:
            index = int(str(target).strip().lstrip("#"))
        except ValueError:
            return None
        for item in self.load().get("results") or []:
            if item.get("index") == index:
                return item
        return None


store = SiteStore()
history = SearchHistory()
