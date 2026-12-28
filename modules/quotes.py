"""Quotes from API Ninjas, ported from the standalone vestafacts.

The v1 original had the quotes call commented out of its rotation, so
this module defaults to disabled - enable it in the admin if wanted.
The quote is shown with its author, under the v1 violet-tile QUOTES
header. The endpoint URL and API key live in secrets.json:
ninjas_quotes_url and api_ninjas_key.
"""

import requests

import frames
import settings

META = {
    "id": "quotes",
    "name": "Quotes",
    "description": "A random quote from API Ninjas (off by default, "
                   "as in v1).",
    "order": 100,
    "group": "content",
    "paged": True,
}

_last = {"text": None}


def render(ctx, cfg, now):
    url = settings.load_secret("ninjas_quotes_url")
    key = settings.load_secret("api_ninjas_key")
    if not url or not key:
        return []
    try:
        resp = requests.get(url, headers={"X-Api-Key": key}, timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return []
    if not data:
        return []
    quote = frames.sanitize(str(data[0].get("quote", "")).strip())
    author = frames.sanitize(str(data[0].get("author", "")).strip())
    if not quote:
        return []
    text = f"{quote} - {author}" if author else quote
    if text == _last["text"]:
        return []
    _last["text"] = text
    time_string = now.strftime("%I:%M")
    long_header = f"{{68}}{{68}}{{68}}QUOTES - {time_string}{{68}}{{68}}{{68}}"
    if frames.text_width(long_header) + len(text) <= 132:
        header = long_header
    else:
        header = "{68}QUOTES{68}"
    return frames.paginate(header, text)
