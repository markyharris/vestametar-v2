# VestaMETAR v2

METAR displays for a [Vestaboard](https://www.vestaboard.com/) split-flap
board, driven by a Raspberry Pi. A clean rewrite of the 2023 v1: same six
screens, restructured around selectable modules like the ledwall project,
talking to Vestaboard's current Cloud API. The former standalone
vestanews and vestafacts programs are modules here too (news, fun facts,
dad jokes, quotes).

## Screens (modules)

Each screen is a module in `modules/` and can be switched on or off, with
its own display time, from the web admin:

| Module | What it shows |
|---|---|
| Raw METAR | The raw METAR text with a flight-category color tile |
| 4-Airport Detail | Wind, speed, visibility, and sky for four airports |
| 12-Airport Categories | Category tiles for up to twelve airports |
| Flight Category (Large) | VFR / MVFR / IFR / LIFR in big letters |
| Decoded METAR | The METAR decoded into readable lines |
| Wind Arrow (Large) | Big wind arrow with speed and direction |
| News Headlines | Latest headline from newsdata.io and newsapi.org, shown when it changes |
| Fun Facts | A random fact from API Ninjas |
| Graphics | A random full-screen graphic (flag, smiley, heart, tree, lightning, airplane, Route 66, Chevy bowtie, Ford oval) |
| Dad Jokes | A random dad joke from API Ninjas |
| Quotes | A random quote from API Ninjas (off by default, as in v1) |

Adding a module is one new file in `modules/` - the engine and the admin
page pick it up automatically.

The content screens can be **interlaced** between the METAR screens
(spread evenly through the rotation instead of grouped at the end),
and a master **display time** in the admin can override every module's
own time with a single interval - both are Display-section settings.
An item too long for one screen (news, facts, jokes, quotes) turns
its pages at the admin's **page time** (30 seconds by default, as
the v1 programs did) rather than waiting out the full display time
for page 2.

## How it works

- `vestametar.py` - the engine. Fetches every configured airport's METAR
  in **one** aviationweather.gov call per refresh, computes flight
  categories from the reports' structured ceiling/visibility values
  (python-metar), then posts each enabled module's frames in turn.
- `webapp.py` - web admin on port 5000 (LAN only): module switches and
  display times, airport lists, display on/off, board clear/test,
  GitHub update check with Update now, Reboot / Shut down, current IP,
  and `/api/status` for Project Finder.
- `board.py` - Vestaboard **Cloud API** client
  (`https://cloud.vestaboard.com/`, `X-Vestaboard-Token` header). Posts
  are paced to the board's ~15-second minimum gap.
- `pir.py` + `greeting.py` - an optional PIR motion sensor (the v1
  wiring: sensor on GPIO17, LED on GPIO2) interrupts the rotation
  with a time-aware greeting - good morning / afternoon / evening -
  then the interrupted screen returns and finishes its time.
  Cooldown, away time (the room must be motion-free for a while
  before a walk-in counts as an arrival, so someone working in the
  room is not greeted over and over), and quiet hours are set in
  the admin. A missing or faulty sensor disables only itself,
  never the rotation. An optional pause switch on GPIO27 (reed
  switch under a magnet cap, or a toggle) freezes the board for
  phone calls: closed, it holds the current screen and posts
  nothing until it opens again, and the LED blinks slowly while
  it is paused.
- Settings live in `config.json` (created from `config.default.json`);
  the engine re-reads it every cycle, so admin changes apply with no
  restart. The API token and the content services' keys/URLs live in
  `secrets.json` - never in git. `migrate_legacy.py` copies the legacy
  programs' settings into it (see HOWTO).

Preview without a board: `python3 vestametar.py --dry-run` prints every
frame as ASCII.

## Setup

See [HOWTO.md](HOWTO.md) for the full build and install guide.

## License

Modified MIT License - see [LICENSE](LICENSE). Free to use, copy, modify,
and distribute; the software may not be sold or distributed for sale
without the author's express permission.
