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

Run these on the Pi, as user `pi`:

```bash
sudo apt update
sudo apt install -y git python3-requests python3-flask comitup
pip3 install --break-system-packages python-metar
cd /home/pi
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

## Test before installing the services

```bash
cd /home/pi/vestametar-v2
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
pi ALL=(root) NOPASSWD: /usr/bin/systemctl restart vestametar vestametar-web, /sbin/reboot, /sbin/shutdown -h now
```

(Path to systemctl/reboot may vary; check with `which systemctl reboot shutdown`.)

## Wi-Fi rehoming

Comitup is installed above: if the Pi cannot join a known network it
broadcasts its own setup access point, so the board can move to a new
home or owner without a keyboard, monitor, or reflash.

## Retiring v1

1. Remove the two v1 lines from `/etc/rc.local` (engine and webapp were
   launched from there as root).
2. Reboot and confirm v2 owns the board:
   `systemctl status vestametar vestametar-web`
3. Delete the old `/home/vestametar` folder when satisfied.
4. Delete the old GitHub repo `markyharris/vestametar` - v1's
   `config.py` in that repo contained live API credentials (rotated
   when v2 was built, so they are already dead; deleting the repo
   removes the billboard).

## Updating

The admin page checks GitHub hourly and flags when an update is
available. **Update now** pulls and restarts both services. Never
reboot the Pi while an update pull is in flight.
