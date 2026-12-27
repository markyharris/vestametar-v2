"""Settings for VestaMETAR v2.

Two files live next to the code (both are git-ignored):

- ``config.json``  - user settings (airports, modules, intervals).
  Created from ``config.default.json`` on first run and rewritten
  atomically, only when something actually changed.
- ``secrets.json`` - the Vestaboard Cloud API token. NEVER committed.
  Copy ``secrets.example.json`` to ``secrets.json`` and paste the token.
  The ``VESTABOARD_TOKEN`` environment variable overrides the file.
"""

import copy
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
DEFAULTS_PATH = BASE_DIR / "config.default.json"
SECRETS_PATH = BASE_DIR / "secrets.json"


def _deep_merge(base, override):
    """Return base updated with override (dicts merged recursively)."""
    merged = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_defaults():
    with open(DEFAULTS_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_config():
    """Current settings: defaults merged with config.json if it exists."""
    cfg = load_defaults()
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
                cfg = _deep_merge(cfg, json.load(fh))
        except (OSError, ValueError):
            pass  # a corrupt config must never kill the engine
    return cfg


def save_config(cfg):
    """Write config.json atomically, only when the content changed."""
    current = load_config()
    if current == cfg:
        return False
    tmp = CONFIG_PATH.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, CONFIG_PATH)
    return True


def config_mtime():
    try:
        return CONFIG_PATH.stat().st_mtime
    except OSError:
        return 0.0


def load_token():
    """Vestaboard Cloud API token, or '' when not configured yet."""
    env = os.environ.get("VESTABOARD_TOKEN", "").strip()
    if env:
        return env
    return load_secret("vestaboard_token")


def load_secrets():
    """All of secrets.json as a dict ({} when missing or unreadable)."""
    if SECRETS_PATH.exists():
        try:
            with open(SECRETS_PATH, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}
    return {}


def load_secret(name):
    """One value from secrets.json, or '' when not set."""
    return str(load_secrets().get(name, "")).strip()
