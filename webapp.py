#!/usr/bin/env python3
"""VestaMETAR v2 - web admin (port 5000, LAN only, no login).

Settings are written to config.json, which the engine re-reads every
cycle - changes apply on their own, with no engine restart (v1 applied
settings by grep-killing the engine and relaunching it with a long
command line).

The module list is generated from the module registry, so a new module
appears here automatically. Also here: display on/off, clear, a test
message, an hourly GitHub update check with an Update now button,
Reboot / Shut down, the current IP, and /api/status for Project Finder.
"""

import os
import socket
import subprocess
import threading
import time
from pathlib import Path

from flask import (Flask, jsonify, redirect, render_template_string,
                   request, send_file)

import board as board_mod
import settings
from modules import module_metas

BASE_DIR = Path(__file__).resolve().parent
VERSION = (BASE_DIR / "VERSION").read_text(encoding="utf-8").strip() \
    if (BASE_DIR / "VERSION").exists() else "2.0.0"

app = Flask(__name__)
app.secret_key = os.urandom(24)

_update = {"available": None, "behind": 0, "checked": "", "error": ""}
_update_in_progress = threading.Event()
_board_status = {"message": ""}


def local_ip():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except OSError:
        return "unknown"


def _git(*args, timeout=60):
    return subprocess.run(["git", "-C", str(BASE_DIR), *args],
                          capture_output=True, text=True, timeout=timeout)


def _check_updates():
    while True:
        try:
            if (BASE_DIR / ".git").exists():
                _git("fetch", "origin", "main", timeout=90)
                out = _git("rev-list", "--count", "HEAD..origin/main")
                behind = int(out.stdout.strip() or 0)
                _update.update(available=behind > 0, behind=behind,
                               checked=time.strftime("%H:%M"), error="")
            else:
                _update.update(available=None, behind=0,
                               checked=time.strftime("%H:%M"),
                               error="not a git checkout")
        except Exception as exc:
            _update.update(available=None, behind=0,
                           checked=time.strftime("%H:%M"), error=str(exc))
        time.sleep(3600)


def _run_update():
    _update_in_progress.set()
    try:
        _git("pull", "--ff-only", timeout=120)
        subprocess.run(["sudo", "-n", "systemctl", "restart",
                        "vestametar", "vestametar-web"],
                       capture_output=True, timeout=60)
    except Exception:
        pass
    finally:
        _update_in_progress.clear()


def _board_action(kind):
    def work():
        try:
            board = board_mod.CloudBoard(settings.load_token())
            if kind == "clear":
                board.clear()
                _board_status["message"] = "Board cleared."
            else:
                board.post_text(f"VESTAMETAR TEST {time.strftime('%I:%M%p')}")
                _board_status["message"] = "Test message sent."
        except Exception as exc:
            _board_status["message"] = f"Board action failed: {exc}"
    threading.Thread(target=work, daemon=True).start()


PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VestaMETAR Admin</title>
<link rel="icon" type="image/svg+xml" href="/icon.svg">
<style>
 body{font-family:system-ui,sans-serif;margin:0;background:#111;color:#eee}
 header{background:#1d3557;padding:14px 20px;display:flex;
   align-items:center;gap:14px}
 header .logo{width:46px;height:46px;border-radius:9px}
 header h1{margin:0;font-size:22px}
 header p{margin:4px 0 0;color:#a8c0dd;font-size:13px}
 main{max-width:760px;margin:0 auto;padding:16px}
 section{background:#1c1c1e;border:1px solid #333;border-radius:10px;
   padding:14px 16px;margin-bottom:14px}
 h2{margin:0 0 10px;font-size:16px;color:#8ecae6}
 label{display:block;margin:8px 0 4px;font-size:14px}
 input[type=text],input[type=number],textarea{width:100%;box-sizing:border-box;
   background:#000;color:#eee;border:1px solid #444;border-radius:6px;
   padding:8px;font-size:14px}
 table{width:100%;border-collapse:collapse}
 td,th{padding:6px 4px;border-bottom:1px solid #2c2c2e;text-align:left;
   font-size:14px;vertical-align:top}
 td.dwell input{width:90px}
 button,.btn{background:#457b9d;color:#fff;border:0;border-radius:6px;
   padding:9px 14px;font-size:14px;cursor:pointer;margin:4px 4px 4px 0}
 button.danger{background:#9d0208}
 .msg{background:#2a4d14;border-radius:6px;padding:8px 12px;margin-bottom:12px}
 .banner{background:#7f4f24;border-radius:6px;padding:8px 12px;margin-bottom:12px}
 small{color:#999}
</style></head><body>
<header><img class="logo" src="/icon.svg" alt="">
<div><h1>VestaMETAR</h1>
<p>Version {{ version }} &middot; Admin at {{ ip }}:5000
 &middot; Board API token {{ "set" if token_set else "NOT set" }}</p></div></header>
<main>
{% if msg %}<div class="msg">{{ msg }}</div>{% endif %}
{% if update.available %}<div class="banner">Update available
 ({{ update.behind }} new commit{{ "s" if update.behind != 1 }}) -
 use Update now in the System section.</div>{% endif %}
{% if board_status %}<div class="msg">{{ board_status }}</div>{% endif %}

<form method="post" action="/save">
<section><h2>Display</h2>
<label><input type="checkbox" name="display_enabled"
 {{ "checked" if cfg.display_enabled }}> Display enabled</label>
<label><input type="checkbox" name="version_tag"
 {{ "checked" if cfg.version_tag }}> Version tag (V2 marker on frames)</label>
<label><input type="checkbox" name="interleave_content"
 {{ "checked" if cfg.interleave_content }}> Interlace content screens
 (news, facts, jokes, quotes) between the METAR screens</label>
<label>Show each display for (seconds) - 0 = each module's own time below
 <input type="number" name="display_seconds" min="0" max="7200"
 value="{{ cfg.display_seconds }}"></label>
<label>Turn the page of a long item (news, facts, jokes, quotes)
 every (seconds) - a multi-page item steps through its pages at
 this pace instead of waiting out the full display time above
 <input type="number" name="page_seconds" min="5" max="600"
 value="{{ cfg.page_seconds }}"></label>
<label>Refresh METAR data every (minutes)
 <input type="number" name="fetch_minutes" min="1" max="120"
 value="{{ cfg.fetch_minutes }}"></label>
</section>

<section><h2>Modules</h2>
<table><tr><th>On</th><th>Module</th><th>Show for (seconds)</th></tr>
{% for m in modules %}
<tr><td><input type="checkbox" name="mod_{{ m.id }}_enabled"
 {{ "checked" if cfg.modules[m.id].enabled }}></td>
<td>{{ m.name }}<br><small>{{ m.description }}</small></td>
<td class="dwell"><input type="number" name="mod_{{ m.id }}_dwell"
 min="20" max="7200" value="{{ cfg.modules[m.id].dwell_seconds }}"></td></tr>
{% endfor %}
</table>
<small>Changes take effect on the next rotation cycle - no restart.</small>
</section>

<section><h2>Airports</h2>
<label>Main airports (single-airport screens), comma separated
 <input type="text" name="airports" value="{{ airports }}"></label>
<label>List airports (multi-airport screens), comma separated
 <textarea name="airports_fc" rows="3">{{ airports_fc }}</textarea></label>
</section>

<section><h2>Motion greeting (PIR sensor)</h2>
<label><input type="checkbox" name="pir_enabled"
 {{ "checked" if cfg.pir_enabled }}> Greet when the PIR sensor sees
 motion (sensor on GPIO17, LED on GPIO2)</label>
<label>Minimum minutes between greetings
 <input type="number" name="pir_cooldown_minutes" min="1" max="240"
 value="{{ cfg.pir_cooldown_minutes }}"></label>
<label>Room must be motion-free for (minutes) before a walk-in
 counts as an arrival - keeps someone working in the room from
 being greeted again and again (0 = any motion counts)
 <input type="number" name="pir_absence_minutes" min="0" max="240"
 value="{{ cfg.pir_absence_minutes }}"></label>
<label>Show the greeting for (seconds)
 <input type="number" name="pir_greeting_seconds" min="10" max="3600"
 value="{{ cfg.pir_greeting_seconds }}"></label>
<label>Quiet hours start (HH:MM, blank = no quiet hours)
 <input type="text" name="pir_quiet_start" placeholder="22:00"
 value="{{ cfg.pir_quiet_start }}"></label>
<label>Quiet hours end (HH:MM)
 <input type="text" name="pir_quiet_end" placeholder="07:00"
 value="{{ cfg.pir_quiet_end }}"></label>
<small>When the greeting fires, the current screen comes back after
 and finishes its time. A sensor fault never stops the rotation.</small>
</section>
<button type="submit">Save settings</button>
</form>

<section><h2>Board</h2>
<form method="post" action="/board">
<button name="kind" value="test">Send test message</button>
<button name="kind" value="clear" class="danger">Clear board</button>
</form></section>

<section><h2>System</h2>
<p>Current IP: {{ ip }} &middot; Update check:
 {{ update.checked or "not yet run" }}
 {% if update.available %} &middot; {{ update.behind }} behind
 {% elif update.available == False %} &middot; up to date{% endif %}
 {% if update.error %} &middot; {{ update.error }}{% endif %}</p>
<form method="post" action="/system">
<button name="action" value="update">Update now</button>
<button name="action" value="reboot" class="danger">Reboot Pi</button>
<button name="action" value="shutdown" class="danger">Shut down Pi</button>
</form></section>
</main></body></html>"""


def _hhmm(text):
    """Normalize an HH:MM string, or '' when it does not parse."""
    try:
        hh, mm = (int(part) for part in str(text).strip().split(":"))
        if 0 <= hh < 24 and 0 <= mm < 60:
            return f"{hh:02d}:{mm:02d}"
    except ValueError:
        pass
    return ""


def _parse_airports(text):
    return [s.strip().upper() for s in text.replace("\n", ",").split(",")
            if s.strip()]


@app.route("/icon.svg")
def icon():
    path = BASE_DIR / "icon.svg"
    if path.exists():
        return send_file(path, mimetype="image/svg+xml")
    return ("", 404)


@app.route("/")
def index():
    cfg = settings.load_config()
    return render_template_string(
        PAGE,
        version=VERSION,
        ip=local_ip(),
        token_set=bool(settings.load_token()),
        cfg=cfg,
        modules=module_metas(),
        airports=", ".join(cfg.get("airports", [])),
        airports_fc=", ".join(cfg.get("airports_fc", [])),
        update=_update,
        board_status=_board_status["message"],
        msg=request.args.get("msg", ""),
    )


@app.route("/save", methods=["POST"])
def save():
    cfg = settings.load_config()
    cfg["display_enabled"] = "display_enabled" in request.form
    cfg["version_tag"] = "version_tag" in request.form
    cfg["interleave_content"] = "interleave_content" in request.form
    try:
        cfg["display_seconds"] = max(
            0, min(7200, int(request.form.get("display_seconds", 0))))
    except ValueError:
        pass
    try:
        cfg["page_seconds"] = max(
            5, min(600, int(request.form.get("page_seconds", 30))))
    except ValueError:
        pass
    try:
        cfg["fetch_minutes"] = max(
            1, min(120, int(request.form.get("fetch_minutes", 10))))
    except ValueError:
        pass
    cfg["pir_enabled"] = "pir_enabled" in request.form
    try:
        cfg["pir_cooldown_minutes"] = max(
            1, min(240, int(request.form.get(
                "pir_cooldown_minutes", 10))))
    except ValueError:
        pass
    try:
        cfg["pir_absence_minutes"] = max(
            0, min(240, int(request.form.get(
                "pir_absence_minutes", 10))))
    except ValueError:
        pass
    try:
        cfg["pir_greeting_seconds"] = max(
            10, min(3600, int(request.form.get(
                "pir_greeting_seconds", 60))))
    except ValueError:
        pass
    cfg["pir_quiet_start"] = _hhmm(request.form.get("pir_quiet_start", ""))
    cfg["pir_quiet_end"] = _hhmm(request.form.get("pir_quiet_end", ""))
    cfg["airports"] = _parse_airports(request.form.get("airports", ""))
    cfg["airports_fc"] = _parse_airports(
        request.form.get("airports_fc", ""))
    modules_cfg = cfg.setdefault("modules", {})
    for meta in module_metas():
        entry = modules_cfg.setdefault(meta["id"], {})
        entry["enabled"] = f"mod_{meta['id']}_enabled" in request.form
        try:
            entry["dwell_seconds"] = max(
                20, min(7200, int(request.form.get(
                    f"mod_{meta['id']}_dwell", 600))))
        except ValueError:
            pass
    settings.save_config(cfg)
    return redirect("/?msg=Settings+saved.")


@app.route("/board", methods=["POST"])
def board_action():
    kind = request.form.get("kind", "")
    if kind in ("clear", "test"):
        _board_action(kind)
        return redirect("/?msg=Board+action+sent.")
    return redirect("/")


@app.route("/system", methods=["POST"])
def system_action():
    action = request.form.get("action", "")
    if action == "update":
        if _update_in_progress.is_set():
            return redirect("/?msg=An+update+is+already+running.")
        threading.Thread(target=_run_update, daemon=True).start()
        return redirect("/?msg=Updating+-+the+admin+page+will+drop+"
                        "for+a+few+seconds.")
    if action in ("reboot", "shutdown"):
        if _update_in_progress.is_set():
            return redirect("/?msg=Wait+for+the+update+to+finish+first.")
        cmd = ["sudo", "-n", "reboot"] if action == "reboot" else \
            ["sudo", "-n", "shutdown", "-h", "now"]

        def delayed():
            time.sleep(1)
            subprocess.run(cmd, capture_output=True, timeout=30)
        threading.Thread(target=delayed, daemon=True).start()
        return redirect(f"/?msg={action.capitalize()}+requested.")
    return redirect("/")


@app.route("/api/status")
def api_status():
    return jsonify({
        "device": "vestametar",
        "name": "VestaMETAR",
        "version": VERSION,
        "ip": local_ip(),
        "update_available": bool(_update.get("available")),
    })


if __name__ == "__main__":
    threading.Thread(target=_check_updates, daemon=True).start()
    app.run(host="0.0.0.0", port=5000)
