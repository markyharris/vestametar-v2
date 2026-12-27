"""Vestaboard Cloud API client.

Talks to the current Cloud API (https://cloud.vestaboard.com/) with the
token created in the Vestaboard web app (API -> Cloud API -> Tokens),
sent as the ``X-Vestaboard-Token`` header. This replaces v1's retired
Installable key/secret/subscription API and the ``vestaboard`` library.

The board drops messages sent more often than about one every 15
seconds, so posts are paced to a 16-second minimum gap.

With ``dry_run=True`` nothing is sent; frames are printed as ASCII.
"""

import json
import time

import requests

import frames

API_URL = "https://cloud.vestaboard.com/"
MIN_POST_GAP = 16.0  # seconds; the board drops faster senders


class BoardError(RuntimeError):
    pass


class CloudBoard:
    def __init__(self, token, dry_run=False):
        self._token = token or ""
        self.dry_run = dry_run
        self._last_post = 0.0

    @property
    def configured(self):
        return bool(self._token)

    def _pace(self):
        wait = MIN_POST_GAP - (time.monotonic() - self._last_post)
        if wait > 0:
            time.sleep(wait)

    def _post(self, payload):
        if self.dry_run:
            if isinstance(payload, list):
                print(frames.grid_to_ascii(payload))
            else:
                print(payload)
            print("-" * frames.COLS)
            return {"dry_run": True}
        if not self.configured:
            raise BoardError("No Vestaboard token configured "
                             "(secrets.json is missing or empty).")
        self._pace()
        try:
            resp = requests.post(
                API_URL,
                headers={"X-Vestaboard-Token": self._token,
                         "Content-Type": "application/json"},
                data=json.dumps(payload),
                timeout=30,
            )
        except requests.RequestException as exc:
            raise BoardError(f"Vestaboard request failed: {exc}") from exc
        self._last_post = time.monotonic()
        if resp.status_code >= 400:
            raise BoardError(f"Vestaboard returned HTTP {resp.status_code}: "
                             f"{resp.text[:200]}")
        try:
            return resp.json()
        except ValueError:
            return {"status": resp.status_code}

    def post_grid(self, grid):
        """Post a 6x22 character-code grid."""
        return self._post(grid)

    def post_text(self, text):
        """Post plain text and let Vestaboard format it."""
        return self._post({"text": text})

    def clear(self):
        return self._post(frames.new_grid(0))

    def read_current(self):
        """Return the message currently on the board (needs Read scope)."""
        if self.dry_run:
            return {"dry_run": True}
        if not self.configured:
            raise BoardError("No Vestaboard token configured.")
        resp = requests.get(
            API_URL,
            headers={"X-Vestaboard-Token": self._token},
            timeout=30,
        )
        if resp.status_code >= 400:
            raise BoardError(f"Vestaboard returned HTTP {resp.status_code}: "
                             f"{resp.text[:200]}")
        return resp.json()
