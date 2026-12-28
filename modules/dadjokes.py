"""Dad jokes from API Ninjas, ported from the standalone vestafacts.

One random joke per cycle, with the v1 yellow-tile DAD JOKES header;
long jokes page across multiple frames. (The v1 original never
recorded which joke it had shown, so repeats slipped through - the
dedupe here works.) The endpoint URL and API key live in
secrets.json: ninjas_jokes_url and api_ninjas_key.
"""

import requests

import frames
import settings

META = {
    "id": "dadjokes",
    "name": "Dad Jokes",
    "description": "A random dad joke from API Ninjas.",
    "order": 90,
    "group": "content",
    "paged": True,
}

_last = {"text": None}


def render(ctx, cfg, now):
    url = settings.load_secret("ninjas_jokes_url")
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
    text = frames.sanitize(str(data[0].get("joke", "")).strip())
    if not text or text == _last["text"]:
        return []
    _last["text"] = text
    time_string = now.strftime("%I:%M")
    long_header = f"{{65}}{{65}}DAD JOKES-{time_string}{{65}}{{65}}"
    if frames.text_width(long_header) + len(text) <= 132:
        header = long_header
    else:
        header = "{65}DAD JOKE{65}"
    return frames.paginate(header, text)
