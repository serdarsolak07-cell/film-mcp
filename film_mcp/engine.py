"""Arama motoru: site arama semasini kesfeder, sonuclari ceker ve puanlar."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Iterable
from urllib.parse import quote_plus, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from .store import fold
from .i18n import localize_note, t

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)

BASE_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

QUERY_PARAMS = (
    "q", "s", "query", "arama", "search", "aranan", "keyword", "kelime",
    "words", "term", "title", "text", "name", "ara", "searchtext",
)

CANDIDATE_PATHS = (
    "/?s={query}",
    "/search?q={query}",
    "/search/?q={query}",
    "/arama?q={query}",
    "/arama/?q={query}",
    "/arama?arama={query}",
    "/arama?kelime={query}",
    "/arama?search={query}",
    "/ara?q={query}",
    "/search?query={query}",
    "/search?keyword={query}",
    "/search?search={query}",
    "/?q={query}",
    "/film-ara?q={query}",
    "/index.php?do=search&subaction=search&story={query}",
    "/?do=search&subaction=search&story={query}",
    "/search/{query}",
    "/arama/{query}",
)

DETAIL_HINTS = (
    "film", "izle", "movie", "watch", "dizi", "bolum", "episode", "sezon",
    "season", "download", "indir", "player", "embed", "video", "detay",
    "detail", "title", "serie", "series", "anime", "manga", "belgesel",
)

LISTING_HINTS = (
    "/filmler", "/kategori", "/category", "/etiket", "/tag", "/arama",
    "/search", "/genre", "/tur/", "/list", "/page/", "/sayfa/", "/toplist",
)

UTILITY_PATHS = (
    "/giris", "/login", "/kayit", "/register", "/signup", "/sign-up", "/help",
    "/yardim", "/sss", "/faq", "/contact", "/iletisim", "/about", "/hakkimizda",
    "/privacy", "/gizlilik", "/dmca", "/terms", "/kullanim", "/premium",
    "/abonelik", "/subscription", "/account", "/hesap", "/profil", "/profile",
    "/rss", "/feed", "/sitemap", "/cookies", "/reklam", "/advertise",
)

CONTAINER_HINTS = (
    "movie", "film", "result", "card", "item", "box", "title", "post",
    "content", "entry", "product", "liste", "list", "grid", "serie",
)

NAV_TEXTS = {
    "anasayfa", "ana sayfa", "home", "iletişim", "iletisim", "contact",
    "hakkımızda", "hakkimizda", "about", "giriş", "giris", "login", "log in",
    "sign up", "signup", "kayıt ol", "kayit ol", "register", "dmca",
    "gizlilik", "privacy", "son eklenenler", "popüler", "populer", "trend",
    "daha fazla", "devamı", "devami", "tümü", "tumu", "see all", "more",
    "fragman", "trailer", "yorumlar", "comments", "paylaş", "paylas",
}

QUALITY_RE = re.compile(
    r"\b(2160p|1080p|720p|480p|4k|uhd|hdr|bluray|blu-ray|brrip|web-?dl|webrip|"
    r"hdrip|dvdrip|camrip|hdcam|full ?hd|turkce dublaj|türkçe dublaj|dublaj|"
    r"altyazılı|altyazili|subtitled|remux|x264|x265|hevc|imax)\b",
    re.I,
)
YEAR_RE = re.compile(r"\b(19[2-9]\d|20[0-4]\d)\b")
SEASON_RE = re.compile(r"\b(s\d{1,2}\s?e\d{1,3}|sezon\s?\d+|season\s?\d+|\d+\.\s?sezon)\b", re.I)
WORD_RE = re.compile(r"[\wğüşıöçĞÜŞİÖÇ'’]+", re.I)

CHROME_CANDIDATES = (
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
    "brave-browser", "microsoft-edge", "chrome",
)


@dataclass
class FetchResult:
    ok: bool
    url: str
    status: int | None = None
    html: str = ""
    error: str | None = None
    elapsed_ms: int = 0
    rendered: bool = False


@dataclass
class SiteSearch:
    site: str
    site_id: str
    status: str
    message: str = ""
    url: str | None = None
    elapsed_ms: int = 0
    rendered: bool = False
    results: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "site": self.site,
            "site_id": self.site_id,
            "status": self.status,
            "message": self.message,
            "search_url": self.url,
            "elapsed_ms": self.elapsed_ms,
            "rendered": self.rendered,
            "count": len(self.results),
            "results": self.results,
        }


_client: httpx.Client | None = None
_client_lock = threading.Lock()
_render_slots = threading.BoundedSemaphore(2)


def http_client() -> httpx.Client:
    global _client
    with _client_lock:
        if _client is None:
            _client = httpx.Client(
                headers=BASE_HEADERS,
                follow_redirects=True,
                timeout=httpx.Timeout(12.0, connect=8.0),
                limits=httpx.Limits(max_connections=16, max_keepalive_connections=8),
            )
        return _client


def _decode(response: httpx.Response) -> str:
    raw = response.content or b""
    candidates = [response.charset_encoding, "utf-8", "windows-1254", "iso-8859-9"]
    for encoding in candidates:
        if not encoding:
            continue
        try:
            return raw.decode(encoding, errors="replace")
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", errors="replace")


def chrome_path() -> str | None:
    for candidate in CHROME_CANDIDATES:
        found = shutil.which(candidate)
        if found:
            return found
    return None


def fetch(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: float = 12.0,
    method: str = "GET",
    data: dict[str, str] | None = None,
) -> FetchResult:
    started = time.perf_counter()
    request_headers = dict(BASE_HEADERS)
    if headers:
        request_headers.update({str(key): str(value) for key, value in headers.items()})
    try:
        if method.upper() == "POST":
            response = http_client().post(url, headers=request_headers, data=data or {}, timeout=timeout)
        else:
            response = http_client().get(url, headers=request_headers, timeout=timeout)
        elapsed = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            return FetchResult(
                ok=False,
                url=str(response.url),
                status=response.status_code,
                error=f"HTTP {response.status_code}",
                elapsed_ms=elapsed,
            )
        return FetchResult(
            ok=True,
            url=str(response.url),
            status=response.status_code,
            html=_decode(response),
            elapsed_ms=elapsed,
        )
    except httpx.HTTPError as exc:
        return FetchResult(
            ok=False,
            url=url,
            error=f"{type(exc).__name__}: {exc}"[:220],
            elapsed_ms=int((time.perf_counter() - started) * 1000),
        )


def render(url: str, timeout: float = 30.0, budget_ms: int = 8000) -> FetchResult:
    """Sayfayi sistemdeki Chrome ile headless render eder (JavaScript destekli siteler icin)."""
    executable = chrome_path()
    started = time.perf_counter()
    if not executable:
        return FetchResult(ok=False, url=url, error="Chrome/Chromium bulunamadi; JS render kullanilamaz.")
    profile = tempfile.mkdtemp(prefix="film-mcp-chrome-")
    command = [
        executable,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--no-first-run",
        "--no-default-browser-check",
        "--hide-scrollbars",
        f"--user-data-dir={profile}",
        f"--virtual-time-budget={budget_ms}",
        "--dump-dom",
        url,
    ]
    with _render_slots:
        try:
            completed = subprocess.run(command, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return FetchResult(
                ok=False, url=url, error="Chrome zaman asimi", rendered=True,
                elapsed_ms=int((time.perf_counter() - started) * 1000),
            )
        except OSError as exc:
            return FetchResult(ok=False, url=url, error=str(exc)[:160], rendered=True)
        finally:
            shutil.rmtree(profile, ignore_errors=True)

    html = completed.stdout.decode("utf-8", errors="replace")
    elapsed = int((time.perf_counter() - started) * 1000)
    if len(html) < 200:
        return FetchResult(ok=False, url=url, error=t("fetch.chrome_empty"), rendered=True, elapsed_ms=elapsed)
    return FetchResult(ok=True, url=url, status=200, html=html, elapsed_ms=elapsed, rendered=True)


def normalize_template(template: str) -> str:
    template = (template or "").strip()
    if not template:
        raise ValueError(t("err.empty_template"))
    template = template.replace("%s", "{query}")
    if "{query}" not in template:
        raise ValueError(t("err.template_no_query"))
    return template


def build_search_url(template: str, query: str) -> str:
    return normalize_template(template).replace("{query}", quote_plus(query.strip()))


def query_tokens(query: str) -> list[str]:
    stop = {
        "the", "a", "an", "of", "and", "ve", "film", "filmi", "filmini", "izle",
        "full", "hd", "movie", "watch", "dizi", "bolum", "bölüm",
    }
    raw = [token for token in re.split(r"[^0-9a-zA-ZğüşıöçĞÜŞİÖÇ]+", fold(query)) if token]
    tokens = [token for token in raw if token not in stop and len(token) > 1]
    return tokens or raw


def _probe_terms(html: str) -> list[str]:
    """Ana sayfadan, arama testinde kullanilacak kisa bir icerik kelimesi sec."""
    if not html:
        return []
    soup = BeautifulSoup(html, "lxml")
    scored: list[tuple[int, str]] = []
    for anchor in soup.find_all("a", href=True):
        if anchor.find_parent(["nav", "header", "footer"]) is not None:
            continue
        text = re.sub(r"\s+", " ", anchor.get_text(" ", strip=True))
        words = WORD_RE.findall(text)
        if not 1 <= len(words) <= 4 or len(text) > 40:
            continue
        if fold(text) in NAV_TEXTS:
            continue
        word = words[0]
        if len(word) < 4 or not word[0].isalpha():
            continue
        scored.append((len(text), word))
    scored.sort(key=lambda item: -item[0])
    terms: list[str] = []
    for _, word in scored:
        if fold(word) not in {fold(term) for term in terms}:
            terms.append(word)
        if len(terms) >= 2:
            break
    return terms


def _candidate_templates(html: str, page_url: str) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    base = page_url or ""
    parsed = urlparse(base)
    origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else base.rstrip("/")

    if html:
        soup = BeautifulSoup(html, "lxml")
        for form in soup.find_all("form"):
            action = form.get("action") or base
            action_url = urljoin(base or origin, action)
            method = (form.get("method") or "get").lower()
            payload: dict[str, str] = {}
            fields: list[str] = []
            for element in form.find_all(["input", "select", "textarea"]):
                name = element.get("name")
                if not name:
                    continue
                element_type = (element.get("type") or "").lower()
                if element_type == "hidden" and element.get("value") is not None:
                    payload[name] = element.get("value") or ""
                    continue
                if element_type in {"submit", "button", "image", "checkbox", "radio", "file", "password", "email"}:
                    continue
                fields.append(name)
            chosen = next((name for name in fields if name.lower() in QUERY_PARAMS), None)
            if chosen is None and fields:
                chosen = next(
                    (name for name in fields if "ara" in name.lower() or "search" in name.lower() or "q" == name.lower()),
                    None,
                )
            if chosen is None:
                continue
            if method == "post":
                candidates.append(
                    {
                        "template": action_url,
                        "method": "POST",
                        "param": chosen,
                        "extra": payload,
                        "source": "form-post",
                    }
                )
                continue
            glue = "&" if "?" in action_url else "?"
            candidates.append(
                {
                    "template": f"{action_url}{glue}{chosen}={{query}}",
                    "method": "GET",
                    "param": chosen,
                    "extra": {},
                    "source": "form-get",
                }
            )

        for element in soup.find_all("input"):
            name = element.get("name")
            if not name or (element.get("type") or "").lower() in {"hidden", "submit", "button", "password", "email"}:
                continue
            if name.lower() in QUERY_PARAMS:
                root = origin.rstrip("/")
                candidates.append(
                    {
                        "template": f"{root}/?{name}={{query}}",
                        "method": "GET",
                        "param": name,
                        "extra": {},
                        "source": "input",
                    }
                )

    for path in CANDIDATE_PATHS:
        candidates.append(
            {
                "template": origin + path,
                "method": "GET",
                "param": "{query}",
                "extra": {},
                "source": "common",
            }
        )

    unique: list[dict[str, Any]] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = f"{candidate['method']}|{candidate['template'].lower()}|{sorted(candidate['extra'].items())}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(candidate)
    return unique


def _anchor_hrefs(html: str) -> set[str]:
    if not html:
        return set()
    soup = BeautifulSoup(html, "lxml")
    return {anchor["href"] for anchor in soup.find_all("a", href=True)}


def _probe_score(html: str, term: str, baseline: set[str] | None = None) -> int:
    """Arama sayfasinda, ana sayfada olmayan yeni eslesmeleri sayar."""
    if not html:
        return 0
    soup = BeautifulSoup(html, "lxml")
    token = fold(term)
    hits = 0
    for anchor in soup.find_all("a", href=True):
        if baseline and anchor["href"] in baseline:
            continue
        haystack = fold(anchor.get_text(" ", strip=True) + " " + anchor["href"].replace("-", " "))
        if token in haystack:
            hits += 1
            if hits >= 8:
                break
    return hits


def _probe(
    candidate: dict[str, Any],
    term: str,
    headers: dict[str, str] | None,
    force_render: bool,
    baseline: set[str] | None = None,
) -> tuple[int, int]:
    if candidate["method"] == "POST":
        result = fetch(
            candidate["template"],
            headers=headers,
            method="POST",
            data={**candidate["extra"], candidate["param"]: term},
            timeout=12.0,
        )
    else:
        result = fetch(build_search_url(candidate["template"], term), headers=headers, timeout=10.0)
    html = result.html
    if (not result.ok or not html) and force_render:
        rendered = render(build_search_url(candidate["template"], term), timeout=25.0)
        if rendered.ok:
            html = rendered.html
    if not html:
        return -1, result.elapsed_ms
    return _probe_score(html, term, baseline), result.elapsed_ms


def detect_search_template(site: dict[str, Any], force: bool = False) -> dict[str, Any]:
    """Site icin arama semasini bulur; sozluk dondurur (template, method, note, confidence)."""
    if site.get("search_template") and not force:
        return {
            "template": site["search_template"],
            "method": site.get("search_method") or "GET",
            "param": site.get("search_param"),
            "extra": site.get("search_extra") or {},
            "confidence": site.get("detect_confidence"),
            "note": localize_note(site.get("detect_note")) or t("detect.saved_template"),
            "checked": False,
        }

    headers = site.get("headers") or {}
    homepage = fetch(site["url"], headers=headers)
    if not homepage.ok and not homepage.html:
        rendered = render(site["url"], timeout=20.0)
        if rendered.ok:
            homepage = rendered
    if not homepage.ok and not homepage.html:
        return {
            "template": None,
            "confidence": None,
            "note": t("detect.unreachable", error=homepage.error),
            "checked": True,
        }

    terms = _probe_terms(homepage.html)
    terms = [term for term in terms if len(term) > 3][:2] + ["matrix"]
    baseline = _anchor_hrefs(homepage.html)
    candidates = _candidate_templates(homepage.html, homepage.url or site["url"])[:12]
    can_render = bool(chrome_path())
    scored: list[tuple[int, int, dict[str, Any]]] = []

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {
            pool.submit(_probe, candidate, terms[0], headers, can_render, baseline): candidate
            for candidate in candidates
        }
        for future in as_completed(futures):
            candidate = futures[future]
            try:
                score, elapsed = future.result()
            except Exception:  # pragma: no cover - savunmaci
                continue
            if score > 0:
                candidate["probe"] = terms[0]
                scored.append((score, elapsed, candidate))
        found_ids = {id(item[2]) for item in scored}
        weak = [candidate for candidate in candidates if id(candidate) not in found_ids]
        secondary = terms[1:] or []
        if secondary and weak:
            retry_futures = {
                pool.submit(_probe, candidate, secondary[0], headers, can_render, baseline): candidate
                for candidate in weak[:6]
            }
            for future in as_completed(retry_futures):
                candidate = retry_futures[future]
                try:
                    score, elapsed = future.result()
                except Exception:  # pragma: no cover - savunmaci
                    continue
                if score > 0:
                    candidate["probe"] = secondary[0]
                    scored.append((score, elapsed, candidate))

    if not scored:
        return {
            "template": None,
            "confidence": None,
            "note": t("detect.not_found"),
            "probe": terms[0],
            "checked": True,
        }

    scored.sort(key=lambda item: (-item[0], item[1]))
    best_score, _, best = scored[0]
    confidence = min(100, 40 + best_score * 12)
    return {
        "template": best["template"],
        "method": best["method"],
        "param": best["param"],
        "extra": best["extra"],
        "confidence": confidence,
        "note": t("detect.candidates", tried=len(scored), best=best_score, source=best["source"]),
        "probe": best.get("probe"),
        "checked": True,
    }


def _clean_text(text: str, limit: int = 160) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()[:limit]


def _quality_tags(*texts: str) -> list[str]:
    found: list[str] = []
    for text in texts:
        for match in QUALITY_RE.findall(text or ""):
            tag = match.strip()
            if fold(tag) not in {fold(item) for item in found}:
                found.append(tag)
    return found[:5]


def _year(*texts: str) -> str | None:
    for text in texts:
        match = YEAR_RE.search(text or "")
        if match:
            return match.group(1)
    return None


TITLE_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6", "span", "div", "p", "strong", "b", "figcaption")


def _anchor_title(anchor, tokens: list[str]) -> tuple[str, bool]:
    """Baglantinin basligini cikarir. (baslik, tam_baslik_mi) dondurur."""
    full = _clean_text(anchor.get_text(" ", strip=True), 220)
    words = WORD_RE.findall(full)
    if len(words) <= 12:
        return full, True

    best: str | None = None
    for element in anchor.find_all(TITLE_TAGS):
        text = _clean_text(element.get_text(" ", strip=True), 120)
        element_words = WORD_RE.findall(text)
        if not 1 <= len(element_words) <= 12 or len(text) < 3:
            continue
        haystack = fold(text)
        if not any(token in haystack for token in tokens):
            continue
        if best is None or len(element_words) < len(WORD_RE.findall(best)):
            best = text
    if best:
        return best, True
    if len(words) > 18:
        return "", False
    return _clean_text(" ".join(words[:12]), 120), False


def _utility_url(url: str) -> bool:
    parsed = urlparse(url)
    path = parsed.path.lower()
    if any(hint in path for hint in UTILITY_PATHS):
        return True
    return any(hint in parsed.query.lower() for hint in ("login", "signup", "register", "logout"))


def extract_results(html: str, page_url: str, query: str, limit: int = 6) -> list[dict[str, Any]]:
    if not html:
        return []
    soup = BeautifulSoup(html, "lxml")
    tokens = query_tokens(query)
    if not tokens:
        return []
    root = soup.find("main") or soup.find("body") or soup
    page_netloc = urlparse(page_url).netloc.lower().removeprefix("www.")
    scored: dict[str, dict[str, Any]] = {}

    for anchor in root.find_all("a", href=True):
        if anchor.find_parent(["nav", "footer", "aside"]) is not None:
            continue
        href = (anchor.get("href") or "").strip()
        if not href or href.lower().startswith(("javascript:", "mailto:", "tel:", "#")):
            continue
        url = urljoin(page_url, href)
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            continue
        if _utility_url(url):
            continue

        text, exact_title = _anchor_title(anchor, tokens)
        if not text:
            image_alt = anchor.find("img")
            alt = (image_alt.get("alt") or "") if image_alt is not None else ""
            text, exact_title = _clean_text(alt, 120), True
        if not text or fold(text) in NAV_TEXTS:
            continue
        words = WORD_RE.findall(text)
        if not words:
            continue

        slug_hay = parsed.path.replace("-", " ").replace("_", " ").replace("/", " ")
        text_hay = fold(text)
        haystack = text_hay + " " + fold(slug_hay)
        matched = [token for token in tokens if token in haystack]
        matched_in_text = [token for token in tokens if token in text_hay]
        if not matched:
            continue
        coverage = len(matched) / len(tokens)
        if coverage < 1 and not (coverage >= 0.5 and matched_in_text):
            continue

        score = 40 + coverage * 45
        if matched_in_text:
            score += 12
        anchor_host = parsed.netloc.lower().removeprefix("www.")
        if anchor_host == page_netloc:
            score += 6
        path_lower = parsed.path.lower()
        if any(hint in path_lower for hint in DETAIL_HINTS):
            score += 10
        if any(hint in path_lower for hint in LISTING_HINTS):
            score -= 26
        if len(words) <= 10:
            score += 8
        if exact_title:
            score += 5

        container = anchor.find_parent(["article", "li", "div", "tr", "section"])
        container_class = ""
        if container is not None:
            container_class = " ".join(container.get("class") or []).lower()
            if any(hint in container_class for hint in CONTAINER_HINTS):
                score += 8
        if anchor.find_parent(["article"]) is not None:
            score += 4

        parent = container
        snippet = ""
        image = None
        if parent is not None:
            snippet = _clean_text(parent.get_text(" ", strip=True), 220)
            img = parent.find("img")
            if img is not None:
                src = img.get("src") or img.get("data-src") or img.get("data-original") or img.get("data-lazy-src") or ""
                if src and not src.startswith("data:"):
                    image = urljoin(page_url, src)

        candidate = {
            "site": None,
            "title": text,
            "url": url,
            "path": parsed.path or "/",
            "snippet": snippet,
            "quality": _quality_tags(text, snippet),
            "year": _year(text, snippet),
            "episode": (SEASON_RE.search(text + " " + snippet).group(0) if SEASON_RE.search(text + " " + snippet) else None),
            "image": image,
            "score": round(score, 1),
        }
        existing = scored.get(url)
        if existing is None or candidate["score"] > existing["score"]:
            scored[url] = candidate

    results = sorted(scored.values(), key=lambda item: -item["score"])

    deduped: list[dict[str, Any]] = []
    seen_titles: dict[str, str] = {}
    for item in results:
        key = fold(item["title"])
        if key in seen_titles and deduped:
            continue
        seen_titles[key] = item["url"]
        deduped.append(item)
    return deduped[:limit]


def search_site(site: dict[str, Any], query: str, limit: int = 6, force_render: bool | None = None) -> SiteSearch:
    started = time.perf_counter()
    headers = site.get("headers") or {}
    template = site.get("search_template")
    detection_fields: dict[str, Any] | None = None

    if not template:
        detection = detect_search_template(site)
        template = detection.get("template")
        if not template:
            return SiteSearch(
                site=site["name"],
                site_id=site["id"],
                status="no_template",
                message=detection.get("note") or t("search.no_template"),
                elapsed_ms=int((time.perf_counter() - started) * 1000),
            )
        detection_fields = {
            "search_template": template,
            "search_method": detection.get("method") or "GET",
            "search_param": detection.get("param"),
            "search_extra": detection.get("extra") or {},
            "detect_confidence": detection.get("confidence"),
            "detect_note": detection.get("note"),
        }
        site = {**site, **{key: value for key, value in detection_fields.items() if value is not None}}

    try:
        search_url = build_search_url(template, query)
    except ValueError as exc:
        return SiteSearch(site=site["name"], site_id=site["id"], status="error", message=str(exc))

    method = (site.get("search_method") or "GET").upper()
    rendered = False
    if method == "POST":
        payload = {**(site.get("search_extra") or {}), (site.get("search_param") or "q"): query}
        page = fetch(template, headers=headers, method="POST", data=payload)
    else:
        page = fetch(search_url, headers=headers)

    prefer_render = site.get("render_js")
    if prefer_render is True or (prefer_render is None and (not page.ok or not page.html)):
        rendered_page = render(search_url, timeout=30.0) if method == "GET" else None
        if rendered_page is not None and rendered_page.ok:
            page = rendered_page
            rendered = True

    if not page.ok or not page.html:
        return SiteSearch(
            site=site["name"],
            site_id=site["id"],
            status="error",
            message=page.error or t("search.page_failed"),
            url=search_url,
            elapsed_ms=int((time.perf_counter() - started) * 1000),
        )

    results = extract_results(page.html, page.url or search_url, query, limit=limit)

    if not results and not rendered:
        rendered_page = render(search_url, timeout=30.0)
        if rendered_page.ok:
            rendered_results = extract_results(rendered_page.html, search_url, query, limit=limit)
            if rendered_results:
                results = rendered_results
                rendered = True

    for item in results:
        item["site"] = site["name"]
        item["site_id"] = site["id"]
        item["search_url"] = search_url

    from .store import store

    if detection_fields:
        try:
            store.update(site["id"], **detection_fields)
        except (LookupError, ValueError):
            pass

    elapsed = int((time.perf_counter() - started) * 1000)
    if not results:
        return SiteSearch(
            site=site["name"],
            site_id=site["id"],
            status="empty",
            message=t("search.empty_results"),
            url=search_url,
            elapsed_ms=elapsed,
            rendered=rendered,
        )
    return SiteSearch(
        site=site["name"],
        site_id=site["id"],
        status="ok",
        url=search_url,
        elapsed_ms=elapsed,
        rendered=rendered,
        results=results,
    )


def search_all(
    query: str,
    sites: Iterable[dict[str, Any]],
    limit_per_site: int = 6,
    max_workers: int = 8,
) -> dict[str, Any]:
    site_list = list(sites)
    started = time.perf_counter()
    if not site_list:
        return {"query": query, "sites": [], "total": 0, "elapsed_ms": 0, "results": []}

    searches: list[SiteSearch] = []
    with ThreadPoolExecutor(max_workers=min(max_workers, len(site_list))) as pool:
        futures = {pool.submit(search_site, site, query, limit_per_site): site for site in site_list}
        for future in as_completed(futures):
            site = futures[future]
            try:
                searches.append(future.result())
            except Exception as exc:  # pragma: no cover - savunmaci
                searches.append(
                    SiteSearch(site=site["name"], site_id=site["id"], status="error", message=str(exc)[:200])
                )

    order = {site["id"]: position for position, site in enumerate(site_list)}
    searches.sort(key=lambda item: order.get(item.site_id, 99))
    elapsed = int((time.perf_counter() - started) * 1000)

    ranked = [item for search in searches for item in search.results]
    ranked.sort(key=lambda item: (-item.get("score", 0), fold(item.get("title", ""))))

    flattened: list[dict[str, Any]] = []
    for position, item in enumerate(ranked, start=1):
        item["index"] = position
        flattened.append(item)

    return {
        "query": query,
        "total": len(flattened),
        "elapsed_ms": elapsed,
        "sites": [search.as_dict() for search in searches],
        "results": flattened,
    }
