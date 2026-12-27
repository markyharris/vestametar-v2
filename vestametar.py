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
    """Sleep up to `seconds`, returning early if the config changed."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if settings.config_mtime() != mtime_at_start:
            return False
        time.sleep(min(5.0, max(0.0, end - time.monotonic())))
    return True


def run_cycle(board, cfg, ctx, dry_run=False, max_dwell=None):
    """Post every enabled module's frames once. True if config changed."""
    mtime_at_start = settings.config_mtime()
    for module in MODULES:
        meta = module.META
        mcfg = cfg.get("modules", {}).get(meta["id"], {})
        if not mcfg.get("enabled", True):
            continue
        try:
            grids = module.render(ctx, cfg, datetime.now())
        except Exception as exc:  # one bad module must not kill the pass
            print(f"[vestametar] module {meta['id']} failed: {exc}",
                  flush=True)
            continue
        dwell = 0 if dry_run else int(mcfg.get("dwell_seconds", 600))
        if max_dwell is not None:
            dwell = min(dwell, max_dwell)
        for grid in grids:
            try:
                board.post_grid(grid)
            except board_mod.BoardError as exc:
                print(f"[vestametar] post failed: {exc}", flush=True)
            if dwell and not _dwell(dwell, mtime_at_start):
                return True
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
            time.sleep(POLL_SECONDS - elapsed)


if __name__ == "__main__":
    sys.exit(main())
