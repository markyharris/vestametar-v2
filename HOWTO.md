# VestaMETAR v2 - Build and Install Guide

Drives a Vestaboard split-flap display with METAR screens from a
Raspberry Pi. This replaces VestaMETAR v1 (2023).

## Parts

- Vestaboard (flagship 6x22 board)
- Raspberry Pi (any model with Wi-Fi; it replaces the v1 Pi in place)
- A Vestaboard **Cloud API token**: sign in at web.vestaboard.com, open
  your board, go to **API -> Cloud API -> Tokens -> Create New Token**,
  enable Read & Write, and save the token somewhere safe - it is shown
  only once.

## Install

Run these on the Pi, as user `vestametar` (this Pi is Debian 11 /
Python 3.9, so pip installs normally - no --break-system-packages):

```bash
sudo apt update
sudo apt install -y git python3-requests python3-flask comitup
pip3 install python-metar
cd /home/vestametar
git clone https://github.com/markyharris/vestametar-v2.git
cd vestametar-v2
```

## Configure

```bash
cp secrets.example.json secrets.json
nano secrets.json        # paste the Cloud API token between the quotes
```

Settings (airports, modules, intervals) start from
`config.default.json` and are managed afterwards from the web admin;
the live file is `config.json`, created on first run. Neither
`secrets.json` nor `config.json` is in git.

## PIR motion greeting (optional)

The sensor wiring is carried over from v1: PIR output to BOARD
pin 11, LED to BOARD pin 3 (BCM GPIO17 and GPIO2 in the code).
The engine service runs as the `vestametar` user, which needs the
`gpio` group for pin access:

```bash
id -nG vestametar          # look for "gpio" in the list
sudo usermod -aG gpio vestametar   # only if it is missing
```

Test the sensor on its own first (prints MOTION / clear as you
walk in and out; give a PIR a minute to settle after power-up):

```bash
python3 pir_test.py        # the standalone pin check
```

Then enable it in the admin under "Motion greeting (PIR sensor)"
and set the cooldown, away time, greeting time, and optional
quiet hours.

## Pause switch (optional, for calls)

For a physical do-not-disturb: wire any contact closure - a
toggle switch, or a reed switch that a magnet cap closes - between
BOARD pin 13 (GPIO27) and pin 14 (ground, right next to it).
Closed = paused: the board holds whatever screen is up and posts
nothing, greetings included, until the switch opens; the rotation
then restarts. The LED on pin 3 blinks slowly the whole time the
board is paused (steady still means a greeting is up, flickering
still means motion). Nothing to configure, and with nothing wired
the pin's internal pull-up keeps the board unpaused. Handy on a
phone or video call, when the board's flipping is a distraction.
`journalctl -u vestametar -f` shows "PIR watcher up" when the
watcher starts, or a one-line "PIR off: ..." if the sensor or the
GPIO library is unavailable - the rotation runs either way.

## Test before installing the services

```bash
cd /home/vestametar/vestametar-v2
python3 vestametar.py --dry-run   # prints every frame as ASCII
python3 vestametar.py --once      # one real rotation on the board
```

## Run it (systemd)

```bash
sudo cp systemd/vestametar.service systemd/vestametar-web.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now vestametar vestametar-web
```

The admin page is at `http://vestametar.local:5000` (or the Pi's IP,
port 5000). The admin's Reboot / Shut down / Update-restart buttons use
passwordless sudo for just those commands; add them with
`sudo visudo -f /etc/sudoers.d/vestametar`:

```
vestametar ALL=(root) NOPASSWD: /usr/bin/systemctl restart vestametar vestametar-web, /sbin/reboot, /sbin/shutdown -h now
```

(Path to systemctl/reboot may vary; check with `which systemctl reboot shutdown`.)

## Wi-Fi rehoming

Comitup is installed above: if the Pi cannot join a known network it
broadcasts its own setup access point, so the board can move to a new
home or owner without a keyboard, monitor, or reflash.

## Retiring v1

1. Remove only the two v1 lines from `/etc/rc.local` (the vestametar
   webapp and engine, launched there as root). **Keep the vestanews and
   vestafacts lines for now** - they come out in the next section, once
   their v2 modules are verified.
2. Reboot and confirm v2 owns the METAR screens:
   `systemctl status vestametar vestametar-web`
3. Delete the old `/home/vestametar/vestametar` folder when satisfied.
4. Delete the old GitHub repo `markyharris/vestametar` - v1's
   `config.py` in that repo contained live API credentials (rotated
   when v2 was built, so they are already dead; deleting the repo
   removes the billboard).

## Folding in vestanews and vestafacts

The news, fun-facts, dad-jokes, and quotes screens are v2 modules now
(`modules/news.py`, `facts.py`, `dadjokes.py`, `quotes.py`; quotes is
off by default, as it was in v1). Their API settings move into
`secrets.json` without ever being displayed:

1. `cd /home/vestametar/vestametar-v2 && git pull`
2. `python3 migrate_legacy.py` - prints which keys were set, never the
   values.
3. `sudo systemctl restart vestametar vestametar-web` and confirm the
   new modules appear in the admin and post to the board.
4. Then retire the standalones: remove the vestanews and vestafacts
   lines from `/etc/rc.local` and stop the running copies
   (`sudo pkill -f "vestanews/vestanews.py"`,
   `sudo pkill -f "vestafacts/vestafacts.py"`). The old folders can be
   deleted once the modules have run clean for a while.

## Updating

The admin page checks GitHub hourly and flags when an update is
available. **Update now** pulls and restarts both services. Never
reboot the Pi while an update pull is in flight.
