"""Language selection for user-facing text.

English is the default. Set FILM_MCP_LANGUAGE=tr (or LANGUAGE=tr, or a
Turkish LANG locale such as tr_TR.UTF-8) to switch to Turkish.
A request can override the process default with a context-local language.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Iterator

SUPPORTED = ("en", "tr")
DEFAULT_LANGUAGE = "en"

_override: ContextVar[str | None] = ContextVar("film_mcp_language", default=None)

_MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "mcp.instructions": (
            "Film and content search assistant. It searches only the sites the user has saved.\n"
            "\n"
            "Typical flow:\n"
            '- "Save this site as X: https://..." -> site_ekle\n'
            '- "Search for the movie Y on my saved sites" -> film_ara\n'
            '- "Open this" / "Open result 3" -> link_ac\n'
            "- Use siteleri_listele, site_guncelle, and site_sil to manage sources.\n"
            "Search results are numbered; link_ac accepts that number."
        ),
        "mcp.argparse": "Film search MCP server",
        "web.argparse": "film-mcp web interface",
        "web.no_open": "Do not open a browser automatically",
        "tool.site_ekle": (
            "Register a new film or content site.\n"
            "\n"
            "Args:\n"
            '    name: Short name for the site (example: "JustWatch"). Use this name in search and open commands.\n'
            '    url: Home page URL (example: "https://example.com"). https:// is added if missing.\n'
            "    search_template: Optional search URL template with a {query} placeholder. "
            "If omitted, it is detected from the site's search form.\n"
            "    notes: Optional note."
        ),
        "tool.siteleri_listele": (
            "List the registered sites.\n"
            "\n"
            "Args:\n"
            "    enabled_only: If true, return only enabled sites."
        ),
        "tool.site_guncelle": (
            "Update a registered site (name, URL, search template, notes, enabled flag).\n"
            "\n"
            "Args:\n"
            "    site: Site name or id.\n"
            "    name: New name.\n"
            "    url: New home page URL (if set, the search template is cleared and rediscovered).\n"
            "    search_template: New search template, with a {query} placeholder.\n"
            "    notes: New note.\n"
            "    enabled: If false, the site is skipped in searches."
        ),
        "tool.site_sil": (
            "Delete a registered site.\n"
            "\n"
            "Args:\n"
            "    site: Site name or id."
        ),
        "tool.site_test": (
            "Run a trial search on a site and verify its search URL.\n"
            "\n"
            "Args:\n"
            "    site: Site name or id.\n"
            "    query: Word or title used for the trial."
        ),
        "tool.arama_adresi_bul": (
            "Rediscover the search URL template for a site.\n"
            "\n"
            "Args:\n"
            "    site: Site name or id."
        ),
        "tool.film_ara": (
            "Search for a film, series, or other title on the registered sites and list numbered results grouped by site.\n"
            "\n"
            "Args:\n"
            '    query: Title to search for (example: "The Matrix", "Breaking Bad season 3").\n'
            "    sites: Optional list of site names; if omitted, all enabled sites are searched.\n"
            "    limit_per_site: Maximum number of results to show per site (1-10)."
        ),
        "tool.son_aramayi_goster": "Return the numbered result list from the last search.",
        "tool.link_ac": (
            "Open a result link in the computer's default browser.\n"
            "\n"
            "Args:\n"
            '    hedef: Number from the last search (example: 3 or "#3") or a full http(s) URL.'
        ),
        "tool.sistem_durumu": "Summarize server status, the number of registered sites, and the last search.",
        "resource.sites": "JSON list of registered sites.",
        "title.site_ekle": "Add site",
        "title.siteleri_listele": "List sites",
        "title.site_guncelle": "Update site",
        "title.site_sil": "Delete site",
        "title.site_test": "Test site",
        "title.arama_adresi_bul": "Find search URL",
        "title.film_ara": "Search",
        "title.son_aramayi_goster": "Show last search",
        "title.link_ac": "Open link",
        "title.sistem_durumu": "System status",
        "msg.saved_ready": "'{name}' was saved. The search URL is ready.",
        "msg.saved_no_template": "'{name}' was saved but no search URL was found: {note}",
        "msg.empty_query": "Provide a film or content title to search for.",
        "msg.sites_not_found": "No registered sites matched these names: {names}",
        "msg.no_sites": "There are no registered sites. Add a source first with 'Save this site as <name>: <url>'.",
        "msg.search_summary": '**Search for "{query}" on {count} site(s) — {total} result(s), {ms} ms**',
        "msg.no_results": "No results could be extracted from any site. Details:",
        "msg.results_heading": "## Results (by site)",
        "msg.site_heading": "### {site} — {count} result(s) ({ms} ms)",
        "msg.search_url": "Search URL: {url}",
        "msg.problems_heading": "## Sites that could not be reached or returned no results",
        "msg.missing_names": "Unknown site names: {names}",
        "msg.open_hint": 'To open a result on your computer, say "open result <number>".',
        "msg.no_last_search": "There is no saved search yet.",
        "msg.last_search_header": "**Last search:** {query} ({at})",
        "msg.not_in_history": "'{target}' is not in the last search list. Run film_ara first, or pass a full URL.",
        "msg.no_url": "No URL to open was found.",
        "msg.opened": "Opened in the browser.",
        "msg.open_failed": "The browser could not be opened; you can open the link yourself.",
        "err.empty_url": "The site URL cannot be empty.",
        "err.empty_name": "The site name cannot be empty.",
        "err.site_not_found": "No registered site found: {ref}. Add it first with 'site_ekle'.",
        "err.site_not_found_short": "No registered site found: {ref}",
        "err.site_exists": "A site named '{name}' is already registered. Use site_guncelle to update it.",
        "err.name_taken": "Another site is already named '{name}'.",
        "err.delete_not_found": "No site to delete was found: {ref}",
        "err.empty_template": "The search template cannot be empty.",
        "err.template_no_query": "The search template must include a {query} placeholder. Example: https://site.com/search?q={query}",
        "err.empty_query_api": "The search query cannot be empty.",
        "err.no_targets": "There are no sites to search. Add a source first.",
        "err.http_only": "Only http(s) URLs can be opened.",
        "err.not_found": "Not found",
        "fetch.chrome_empty": "Chrome returned an empty page",
        "detect.manual": "entered manually",
        "detect.saved_template": "saved template",
        "detect.unreachable": "Could not reach the site ({error}). Check the URL; the site may be behind Cloudflare or a VPN.",
        "detect.not_found": (
            "The search URL could not be detected automatically. Enter the search page URL yourself "
            "(example: https://site.com/search?q={query}). To try JavaScript rendering, turn on the JS render option."
        ),
        "detect.candidates": "{tried} candidate(s) tried, best match {best} result(s) ({source})",
        "search.no_template": "No search URL was found.",
        "search.page_failed": "the page could not be fetched",
        "search.empty_results": (
            "The page opened but no matching results could be extracted. The site may load via JavaScript; "
            "turn on the JS render option in the site settings, or enter the search URL yourself."
        ),
    },
    "tr": {
        "mcp.instructions": (
            "Film ve içerik arama asistanı. Yalnızca kullanıcının kaydettiği sitelerde arama yapar.\n"
            "\n"
            "Tipik akış:\n"
            '- "Bu siteyi X ismiyle kaydet: https://..." -> site_ekle\n'
            '- "Kayıtlı sitelerimde Y filmini ara" -> film_ara\n'
            '- "Bunu aç" / "3. sonucu aç" -> link_ac\n'
            "- Kaynakları yönetmek için siteleri_listele, site_guncelle, site_sil kullan.\n"
            "Arama sonuçları numaralanır; link_ac bu numarayı kabul eder."
        ),
        "mcp.argparse": "Film arama MCP sunucusu",
        "web.argparse": "film-mcp web arayüzü",
        "web.no_open": "Tarayıcıyı otomatik açma",
        "tool.site_ekle": (
            "Yeni bir film/içerik sitesi kaydeder.\n"
            "\n"
            "Args:\n"
            '    name: Sitenin kısa adı (örnek: "JustWatch"). Arama ve açma komutlarında bu adı kullanırsın.\n'
            '    url: Sitenin ana adresi (örnek: "https://example.com"). https:// yoksa eklenir.\n'
            "    search_template: İsteğe bağlı arama adresi şablonu, {query} yer tutucusuyla. "
            "Verilmezse site formundan otomatik bulunur.\n"
            "    notes: İsteğe bağlı not."
        ),
        "tool.siteleri_listele": (
            "Kayıtlı siteleri listeler.\n"
            "\n"
            "Args:\n"
            "    enabled_only: True ise sadece aktif siteleri döndürür."
        ),
        "tool.site_guncelle": (
            "Kayıtlı bir siteyi günceller (ad, adres, arama şablonu, not, aktiflik).\n"
            "\n"
            "Args:\n"
            "    site: Sitenin adı veya id'si.\n"
            "    name: Yeni ad.\n"
            "    url: Yeni ana adres (verilirse arama şablonu sıfırlanıp yeniden bulunur).\n"
            "    search_template: Yeni arama şablonu, {query} yer tutucusuyla.\n"
            "    notes: Yeni not.\n"
            "    enabled: False ise site aramalara katılmaz."
        ),
        "tool.site_sil": (
            "Kayıtlı bir siteyi siler.\n"
            "\n"
            "Args:\n"
            "    site: Sitenin adı veya id'si."
        ),
        "tool.site_test": (
            "Bir sitede deneme araması yapar ve arama adresini doğrular.\n"
            "\n"
            "Args:\n"
            "    site: Sitenin adı veya id'si.\n"
            "    query: Deneme için kullanılacak kelime."
        ),
        "tool.arama_adresi_bul": (
            "Bir sitenin arama adresi şablonunu yeniden keşfeder.\n"
            "\n"
            "Args:\n"
            "    site: Sitenin adı veya id'si."
        ),
        "tool.film_ara": (
            "Kayıtlı sitelerde film/dizi/içerik arar ve site bazında sonuçları numaralı listeler.\n"
            "\n"
            "Args:\n"
            '    query: Aranacak film veya içerik adı (örnek: "The Matrix", "Breaking Bad 3. sezon").\n'
            "    sites: İsteğe bağlı site adları; verilmezse tüm aktif siteler aranır.\n"
            "    limit_per_site: Her siteden en fazla kaç sonuç gösterilsin (1-10)."
        ),
        "tool.son_aramayi_goster": "Son yapılan aramanın numaralı sonuç listesini döndürür.",
        "tool.link_ac": (
            "Bir sonuç linkini bilgisayarın varsayılan tarayıcısında açar.\n"
            "\n"
            "Args:\n"
            '    hedef: Son arama listesindeki numara (örnek 3 veya "#3") ya da doğrudan bir http(s) adresi.'
        ),
        "tool.sistem_durumu": "Sunucunun durumunu, kayıtlı site sayısını ve son aramayı özetler.",
        "resource.sites": "Kayıtlı sitelerin JSON listesi.",
        "title.site_ekle": "Site ekle",
        "title.siteleri_listele": "Siteleri listele",
        "title.site_guncelle": "Siteyi güncelle",
        "title.site_sil": "Siteyi sil",
        "title.site_test": "Siteyi dene",
        "title.arama_adresi_bul": "Arama adresini bul",
        "title.film_ara": "Ara",
        "title.son_aramayi_goster": "Son aramayı göster",
        "title.link_ac": "Linki aç",
        "title.sistem_durumu": "Sistem durumu",
        "msg.saved_ready": "'{name}' kaydedildi. Arama adresi hazır.",
        "msg.saved_no_template": "'{name}' kaydedildi ama arama adresi bulunamadı: {note}",
        "msg.empty_query": "Aranacak bir film/içerik adı verin.",
        "msg.sites_not_found": "Bu adlarla kayıtlı site bulunamadı: {names}",
        "msg.no_sites": "Kayıtlı site yok. Önce 'Bu siteyi <ad> ismiyle kaydet: <link>' diyerek kaynak ekleyin.",
        "msg.search_summary": '**"{query}" için {count} sitede arama yapıldı — {total} sonuç, {ms} ms**',
        "msg.no_results": "Hiçbir sitede sonuç çıkarılamadı. Ayrıntılar:",
        "msg.results_heading": "## Sonuçlar (site bazında)",
        "msg.site_heading": "### {site} — {count} sonuç ({ms} ms)",
        "msg.search_url": "Arama adresi: {url}",
        "msg.problems_heading": "## Ulaşılamayan / sonuç çıkmayan siteler",
        "msg.missing_names": "Bulunamayan site adları: {names}",
        "msg.open_hint": 'Bir sonucu bilgisayarınızda açmak için "<numara>. sonucu aç" deyin.',
        "msg.no_last_search": "Henüz kayıtlı bir arama yok.",
        "msg.last_search_header": "**Son arama:** {query} ({at})",
        "msg.not_in_history": "'{target}' son arama listesinde yok. Önce film_ara ile arama yapın veya tam adresi verin.",
        "msg.no_url": "Açılacak bir adres bulunamadı.",
        "msg.opened": "Tarayıcıda açıldı.",
        "msg.open_failed": "Tarayıcı açılamadı; linki elle açabilirsiniz.",
        "err.empty_url": "Site adresi boş olamaz.",
        "err.empty_name": "Site adı boş olamaz.",
        "err.site_not_found": "Kayıtlı site bulunamadı: {ref}. Önce 'site_ekle' ile ekleyin.",
        "err.site_not_found_short": "Kayıtlı site bulunamadı: {ref}",
        "err.site_exists": "'{name}' adında bir site zaten kayıtlı. Güncellemek için site_guncelle kullanın.",
        "err.name_taken": "'{name}' adında başka bir site var.",
        "err.delete_not_found": "Silinecek site bulunamadı: {ref}",
        "err.empty_template": "Arama şablonu boş olamaz.",
        "err.template_no_query": "Arama şablonunda {query} yer tutucusu olmalı. Örnek: https://site.com/arama?q={query}",
        "err.empty_query_api": "Arama metni boş olamaz.",
        "err.no_targets": "Aranacak site yok. Önce bir kaynak ekleyin.",
        "err.http_only": "Sadece http(s) adresleri açılabilir.",
        "err.not_found": "Bulunamadı",
        "fetch.chrome_empty": "Chrome boş sayfa döndürdü",
        "detect.manual": "elle girildi",
        "detect.saved_template": "kayıtlı şablon",
        "detect.unreachable": "Siteye ulaşılamadı ({error}). Adresi kontrol edin; site Cloudflare/VPN arkasında olabilir.",
        "detect.not_found": (
            "Arama adresi otomatik bulunamadı. Arama sayfasının adresini elle girin "
            "(örnek: https://site.com/arama?q={query}). Siteyi JS render ile denemek için "
            "'JS render' seçeneğini açın."
        ),
        "detect.candidates": "{tried} aday denendi, en iyi eşleşme {best} sonuç ({source})",
        "search.no_template": "Arama adresi bulunamadı.",
        "search.page_failed": "sayfa alınamadı",
        "search.empty_results": (
            "Sayfa açıldı ama eşleşen sonuç çıkarılamadı. Site JavaScript ile yüklüyor olabilir; "
            "site ayarlarından 'JS render' seçeneğini açın veya arama adresini elle girin."
        ),
    },
}

# Map previously stored Turkish/English detect notes back to keys.
_NOTE_ALIASES = {
    "elle girildi": "detect.manual",
    "entered manually": "detect.manual",
    "kayitli sablon": "detect.saved_template",
    "kayıtlı şablon": "detect.saved_template",
    "saved template": "detect.saved_template",
}


def parse_language(value: str | None) -> str | None:
    """Return 'en' or 'tr' from a raw env/header/locale value, else None."""
    if not value:
        return None
    for part in str(value).replace("-", "_").split(":"):
        token = part.strip().split(".")[0].strip().lower()
        if not token:
            continue
        code = token.split("_")[0]
        if code in SUPPORTED:
            return code
    return None


def detect_language() -> str:
    for key in ("FILM_MCP_LANGUAGE", "LANGUAGE"):
        found = parse_language(os.environ.get(key))
        if found:
            return found
    found = parse_language(os.environ.get("LANG"))
    return found or DEFAULT_LANGUAGE


def get_language() -> str:
    override = _override.get()
    if override in SUPPORTED:
        return override
    return detect_language()


def set_language(language: str | None) -> object:
    """Set a context-local language override. Returns a reset token."""
    parsed = parse_language(language)
    return _override.set(parsed)


def reset_language(token: object) -> None:
    _override.reset(token)  # type: ignore[arg-type]


@contextmanager
def language_context(language: str | None) -> Iterator[str]:
    token = set_language(language)
    try:
        yield get_language()
    finally:
        reset_language(token)


def t(key: str, **kwargs: Any) -> str:
    lang = get_language()
    table = _MESSAGES.get(lang) or _MESSAGES[DEFAULT_LANGUAGE]
    text = table.get(key) or _MESSAGES[DEFAULT_LANGUAGE].get(key) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def localize_note(note: str | None) -> str:
    if not note:
        return ""
    key = _NOTE_ALIASES.get(note.strip()) or _NOTE_ALIASES.get(note.strip().lower())
    if key:
        return t(key)
    return note
