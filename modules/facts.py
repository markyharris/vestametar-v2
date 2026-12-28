"""Fun facts from API Ninjas, ported from the standalone vestafacts.

One random fact per cycle, with the v1 orange-tile FUN FACTS header;
long facts page across multiple frames. The endpoint URL and API key
live in secrets.json: ninjas_facts_url and api_ninjas_key.
"""

import requests

import frames
import settings

META = {
    "id": "facts",
    "name": "Fun Facts",
    "description": "A random fun fact from API Ninjas.",
    "order": 80,
    "group": "content",
    "paged": True,
}

_last = {"text": None}


def render(ctx, cfg, now):
    url = settings.load_secret("ninjas_facts_url")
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
    text = frames.sanitize(str(data[0].get("fact", "")).strip())
    if not text or text == _last["text"]:
        return []
    _last["text"] = text
    time_string = now.strftime("%I:%M")
    long_header = f"{{64}}{{64}}FUN FACTS-{time_string}{{64}}{{64}}"
    if frames.text_width(long_header) + len(text) <= 132:
        header = long_header
    else:
        header = "{64}FUN FACT{64}"
    return frames.paginate(header, text)
