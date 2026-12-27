#!/usr/bin/env python3
"""One-time migration from the legacy vestanews / vestafacts programs.

Copies their API settings into this repo's secrets.json:

- vestanews/config.py  -> newsdata_url, newsapi_url
- vestafacts/config.py -> ninjas_facts_url, ninjas_jokes_url,
  ninjas_quotes_url (v1 appended "1" as the limit at request time, so
  the stored URL has it baked in)
- the API Ninjas key hard-coded in vestafacts.py -> api_ninjas_key

Values are never printed - only which keys were set. The existing
vestaboard_token in secrets.json is preserved. Run on the Pi from the
vestametar-v2 folder:

    python3 migrate_legacy.py
"""

import importlib.util
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
LEGACY = BASE.parent  # the folder holding vestanews/ and vestafacts/


def load_config(folder):
    path = LEGACY / folder / "config.py"
    spec = importlib.util.spec_from_file_location(f"legacy_{folder}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    secrets_path = BASE / "secrets.json"
    secrets = {}
    if secrets_path.exists():
        try:
            secrets = json.loads(secrets_path.read_text(encoding="utf-8"))
        except ValueError:
            secrets = {}

    found = {}
    try:
        news = load_config("vestanews")
        found["newsdata_url"] = getattr(news, "url", "")
        found["newsapi_url"] = getattr(news, "url1", "")
    except Exception as exc:
        print(f"vestanews config could not be read: {exc}")
    try:
        facts = load_config("vestafacts")
        found["ninjas_facts_url"] = getattr(facts, "url", "")
        found["ninjas_jokes_url"] = getattr(facts, "url1", "")
        quotes_url = getattr(facts, "url2", "")
        found["ninjas_quotes_url"] = quotes_url + "1" if quotes_url else ""
        source = (LEGACY / "vestafacts" / "vestafacts.py").read_text(
            encoding="utf-8")
        match = re.search(r"apikey\s*=\s*'([^']+)'", source)
        if match:
            found["api_ninjas_key"] = match.group(1)
    except Exception as exc:
        print(f"vestafacts config could not be read: {exc}")

    for key in sorted(found):
        print(f"{key}: {'set' if found[key] else 'MISSING'}")
        if found[key]:
            secrets[key] = found[key]

    tmp = secrets_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(secrets, indent=2) + "\n", encoding="utf-8")
    tmp.replace(secrets_path)
    secrets_path.chmod(0o600)
    print("secrets.json updated (values not shown)")


if __name__ == "__main__":
    main()
