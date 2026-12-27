# VestaMETAR v2 - refactor plan (Dec 26, 2026)

## Repo strategy
- NEW repo (Mark creates it, private, empty - no README/license; Buster supplies files).
  Name: vestametar-v2 (confirmed by Mark, Dec 26, 2026).
- Secrets NEVER in git: engine/admin read `secrets.json` in the app folder
  (untracked, .gitignore'd); repo carries `secrets.example.json` only.
- OLD repo (markyharris/vestametar, public, has live credentials in
  config.py) is deleted LAST - after v2 is deployed and verified on the Pi.
- Credential rotation is the real fix for the leak and is independent of
  the repos: at web.vestaboard.com -> API -> delete the existing
  Installable, create a new one. New credentials go straight into the
  Pi's secrets.json at deploy time - never into chat or git.

## Architecture (ledwall pattern)
- `vestametar.py` - engine: loads config.json, fetches all METARs in ONE
  aviationweather.gov API call per cycle, walks enabled modules in
  order, posts each frame, dwells per-module interval. Re-reads
  config.json every cycle (no kill/relaunch, no data.txt, no argv).
- `modules/` - one file per screen, standard interface:
  meta (id, name, description, default dwell) + render(ctx) -> text
  (for Board.post) or 6x22 grid (for Board.raw). Registry auto-discovers
  modules; admin checkboxes are generated from the registry.
  First modules = the six v1 screens, bugs fixed in the move:
  raw_metar, multi12, multi4, fc_large, decoded, wind_arrow.
  Then: jokes, clock.
- `weather.py` - fetch + decode (named to avoid shadowing the python-metar package) + flight category from STRUCTURED fields
  (ceiling = lowest BKN/OVC/VV layer; vis in SM incl. fractions).
  Fixes v1's string-parsing category bugs (3000 ft + 10 SM != LIFR).
- `webapp.py` - Flask admin in the house pattern: module checkboxes
  from the registry, intervals, airport lists, display on/off/clear,
  Reboot + Shut down, current IP, update-available flag + Update now
  (hourly GitHub check), /api/status for Project Finder
  ("device": "vestametar").
- `config.json` - shared settings, atomic write-on-change (Bible Clock
  pattern). config.py goes away.
- Board access via the `vestaboard` pip library (post/raw), same as v1.
- No RPi.GPIO import unless the PIR is enabled (lazy import inside the
  PIR module) - engine stays portable.
- systemd units (engine + web) instead of rc.local/sudo.
- Comitup for rehoming; Modified MIT license (Mark's standard text).
- Dry-run mode: VESTAMETAR_DRYRUN=1 prints frames instead of posting,
  so modules can be tested off-board.

## Phases
1. Structure + six modules + engine + config.json (dry-run testable).
2. Admin page + systemd + update flag + Finder endpoint; deploy to Pi.
3. New modules (jokes first), PIR as an optional module if wanted.

## Deploy checklist (Pi)
- Rotate Vestaboard credentials (Mark, on the Vestaboard site).
- Clone new repo, create secrets.json with the NEW credentials.
- pip install vestaboard python-metar flask (as before).
- Install systemd units, disable the rc.local lines.
- Verify rotation on the board, verify admin, verify Finder sees it.
- Delete the old GitHub repo.
