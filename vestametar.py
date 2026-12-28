#!/usr/bin/env python3
"""VestaMETAR v2 - engine.

Fetches METARs for all configured airports in one aviationweather.gov
call, then walks the enabled display modules in registry order,
posting each module's frames to the Vestaboard and dwelling on each
for the module's configured time.

Settings are re-read from config.json every cycle, so changes made in
the web admin take effect on their own - no restart, no relaunch
(v1 applied settings by killing the engine and passing a long
command line; that machinery is gone).

A PIR motion sensor (pir.py) can interrupt a frame's dwell with a
greeting (greeting.py); the interrupted frame is re-posted afterwards
and finishes the dwell it had left, so the rotation resumes where it
was instead of restarting.

Usage:
    python3 vestametar.py            run the rotation
    python3 vestametar.py --once     one rotation, then exit
    python3 vestametar.py --dry-run  print frames as ASCII, send nothing
"""

import argparse
import sys
import time
from datetime import datetime

import board as board_mod
import greeting
import pir
import weather
import settings
from modules import MODULES

POLL_SECONDS = 15


def _station_union(cfg):
    ids = []
    for key in ("airports", "airports_fc"):
        for station in cfg.get(key, []):
            station = station.strip().upper()
            if station and station not in ids:
                ids.append(station)
    return ids


def _dwell(seconds, mtime_at_start):
    """Sleep up to `seconds`, in short chunks.

    Returns (status, remaining): "done" when the full time elapsed,
    "config" when the config changed, "pir" when the PIR watcher
    fired, "paused" when the pause switch is closed.
    `remaining` is the dwell time left when it stopped early.
    """
    end = time.monotonic() + seconds
    while True:
        remaining = end - time.monotonic()
        if remaining <= 0:
            return "done", 0.0
        if pir.paused():
            return "paused", remaining
        if settings.config_mtime() != mtime_at_start:
            return "config", remaining
        if pir.trigger.is_set():
            return "pir", remaining
        time.sleep(min(1.0, remaining))


def _serve_greeting(board, cap=None):
    """Post the PIR greeting and hold it for its configured time.

    Settings are re-read here, so a greeting that was queued just
    before the PIR was switched off in the admin never posts.
    Returns "config" if the config changed while the greeting was
    up (the caller then restarts the cycle, as for any config
    change), "paused" if the pause switch closed, else "ok".
    """
    pir.trigger.clear()
    cfg = settings.load_config()
    if not cfg.get("pir_enabled", False):
        return "ok"
    pir.mark_greeted()
    try:
        seconds = max(10, int(cfg.get("pir_greeting_seconds", 60) or 60))
    except (TypeError, ValueError):
        seconds = 60
    if cap is not None:
        seconds = min(seconds, cap)
    try:
        board.post_grid(greeting.render(datetime.now()))
    except board_mod.BoardError as exc:
        print(f"[vestametar] greeting post failed: {exc}", flush=True)
        return "ok"
    print("[vestametar] PIR greeting posted.", flush=True)
    pir.led(True)
    try:
        status, _ = _dwell(seconds, settings.config_mtime())
    finally:
        pir.led(False)
    pir.trigger.clear()  # a trigger during the greeting is spent
    if status in ("config", "paused"):
        return status
    return "ok"


def _playlist(cfg):
    """Enabled modules in display order.

    With interleave_content on (the default), the content modules
    (news, facts, dad jokes, quotes) are spread evenly between the
    METAR modules instead of all coming at the end of the rotation.
    """
    enabled = []
    for module in MODULES:
        mcfg = cfg.get("modules", {}).get(module.META["id"], {})
        if mcfg.get("enabled", True):
            enabled.append(module)
    if not cfg.get("interleave_content", True):
        return enabled
    metar = [m for m in enabled
             if m.META.get("group", "metar") == "metar"]
    content = [m for m in enabled if m.META.get("group") == "content"]
    if not metar or not content:
        return enabled
    step = max(1, round(len(metar) / (len(content) + 1)))
    out, ci = [], 0
    for i, module in enumerate(metar):
        out.append(module)
        if (i + 1) % step == 0 and ci < len(content):
            out.append(content[ci])
            ci += 1
    out.extend(content[ci:])
    return out


def _dwell_for(cfg, mcfg, dry_run=False, max_dwell=None):
    """Seconds to show one frame of a module.

    The master display_seconds setting, when above zero, overrides
    every module's own dwell - one number dictating the interval
    between displays.
    """
    if dry_run:
        return 0
    dwell = int(mcfg.get("dwell_seconds", 600))
    master = int(cfg.get("display_seconds", 0) or 0)
    if master > 0:
        dwell = master
    if max_dwell is not None:
        dwell = min(dwell, max_dwell)
    return dwell


def _page_dwell(cfg, dwell):
    """Seconds per page of a multi-page paginated item.

    A long quote or news item flows over several screens; making the
    reader wait the module's full dwell for page 2 feels broken, so
    pages turn at page_seconds instead (the v1 programs paged at
    30 seconds a page) - never slower than the dwell itself, so a
    module set faster than the page time keeps its own pace.
    """
    try:
        page = int(cfg.get("page_seconds", 30) or 30)
    except (TypeError, ValueError):
        page = 30
    return min(dwell, max(5, min(600, page)))


def run_cycle(board, cfg, ctx, dry_run=False, max_dwell=None):
    """Post every enabled module's frames once.

    True if the config changed mid-cycle, "paused" if the pause
    switch closed (nothing further is posted either way).
    """
    mtime_at_start = settings.config_mtime()
    for module in _playlist(cfg):
        meta = module.META
        mcfg = cfg.get("modules", {}).get(meta["id"], {})
        try:
            grids = module.render(ctx, cfg, datetime.now())
        except Exception as exc:  # one bad module must not kill the pass
            print(f"[vestametar] module {meta['id']} failed: {exc}",
                  flush=True)
            continue
        dwell = _dwell_for(cfg, mcfg, dry_run=dry_run, max_dwell=max_dwell)
        if meta.get("paged") and len(grids) > 1:
            dwell = _page_dwell(cfg, dwell)
        for grid in grids:
            try:
                board.post_grid(grid)
            except board_mod.BoardError as exc:
                print(f"[vestametar] post failed: {exc}", flush=True)
            remaining = dwell
            while remaining > 0:
                status, remaining = _dwell(remaining, mtime_at_start)
                if status == "done":
                    break
                if status == "config":
                    return True
                if status == "paused":
                    return "paused"
                # PIR trigger: greet, then put the interrupted frame
                # back up and let it finish the dwell it had left.
                outcome = _serve_greeting(board, cap=max_dwell)
                if outcome == "config":
                    return True
                if outcome == "paused":
                    return "paused"
                try:
                    board.post_grid(grid)
                except board_mod.BoardError as exc:
                    print(f"[vestametar] post failed: {exc}",
                          flush=True)
    return False


def main():
    parser = argparse.ArgumentParser(description="VestaMETAR v2 engine")
    parser.add_argument("--once", action="store_true",
                        help="run one rotation (20s per frame) and exit")
    parser.add_argument("--dry-run", action="store_true",
                        help="print frames as ASCII instead of posting")
    args = parser.parse_args()

    board = board_mod.CloudBoard(settings.load_token(),
                                 dry_run=args.dry_run)
    if not board.configured and not args.dry_run:
        print("[vestametar] WARNING: no Vestaboard token in secrets.json; "
              "posts will fail until one is added.", flush=True)
    if not args.dry_run:
        pir.start()

    ctx = {}
    ctx_fetched = 0.0
    while True:
        cycle_start = time.monotonic()
        cfg = settings.load_config()
        if not cfg.get("display_enabled", True):
            if args.once or args.dry_run:
                print("[vestametar] display is off in settings.",
                      flush=True)
                return 0
            time.sleep(POLL_SECONDS)
            continue
        if pir.paused() and not args.once:
            # Physical do-not-disturb (pause switch, GPIO27): hold
            # whatever frame is up, post nothing, and drop any
            # greeting that queued during the pause. The rotation
            # restarts fresh when the switch opens.
            while pir.paused():
                pir.trigger.clear()
                time.sleep(1)
            continue
        if pir.trigger.is_set() and cfg.get("pir_enabled", False):
            _serve_greeting(board, cap=20 if args.once else None)
        if args.dry_run and cfg.get("pir_enabled", False):
            print("[vestametar] PIR greeting frame (simulated trigger):",
                  flush=True)
            board.post_grid(greeting.render(datetime.now()))
        fetch_seconds = max(60, int(cfg.get("fetch_minutes", 10)) * 60)
        if not ctx or (time.monotonic() - ctx_fetched) >= fetch_seconds:
            try:
                ctx = weather.build_context(_station_union(cfg))
                ctx_fetched = time.monotonic()
            except Exception as exc:  # keep showing the last good data
                print(f"[vestametar] METAR fetch failed: {exc}",
                      flush=True)
                if not ctx:
                    time.sleep(POLL_SECONDS)
                    continue
        run_cycle(board, cfg, ctx, dry_run=args.dry_run,
                  max_dwell=20 if args.once else None)
        if args.once or args.dry_run:
            return 0
        elapsed = time.monotonic() - cycle_start
        if elapsed < POLL_SECONDS:
            # Wakes early if the PIR fires; the next cycle's first
            # step then serves the greeting before anything else.
            pir.trigger.wait(POLL_SECONDS - elapsed)


if __name__ == "__main__":
    sys.exit(main())
