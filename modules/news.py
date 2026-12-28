"""News headlines, ported from the standalone vestanews program.

Shows the newest headline from each configured service (newsdata.io
and newsapi.org), with the v1 red-tile BREAKING NEWS header. A headline
is only shown once - if it has not changed since the last cycle, the
source contributes no frame. The service URLs (which carry the API
keys) live in secrets.json: newsdata_url and newsapi_url.
"""

import requests

import frames
import settings

META = {
    "id": "news",
    "name": "News Headlines",
    "description": "The latest headline from each news service, shown "
                   "when it changes.",
    "order": 70,
    "group": "content",
    "paged": True,
}

_last = {"newsdata": None, "newsapi": None}


def _headline(source):
    if source == "newsdata":
        url = settings.load_secret("newsdata_url")
        if not url:
            return None
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        if not data.get("totalResults"):
            return None
        results = data.get("results") or []
        return results[0].get("title") if results else None
    url = settings.load_secret("newsapi_url")
    if not url:
        return None
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("totalResults"):
        return None
    articles = data.get("articles") or []
    return articles[0].get("title") if articles else None


def render(ctx, cfg, now):
    time_string = now.strftime("%I:%M")
    out = []
    for source in ("newsdata", "newsapi"):
        try:
            title = _headline(source)
        except Exception:
            title = None
        if not title:
            continue
        title = frames.sanitize(title)
        if not title or title == _last[source]:
            continue
        _last[source] = title
        if len(title) >= 110:  # v1 switched to the short header at 110
            header = "{63}NEWS{63}"
        else:
            header = f"{{63}}BREAKING NEWS-{time_string}{{63}}"
        out.extend(frames.paginate(header, title))
    return out
