"""PIR motion sensor watcher.

Mark's v1 wiring, unchanged: sensor output on BOARD pin 11, LED on
BOARD pin 3. This file numbers pins in BCM, where those are GPIO17
and GPIO2. (GPIO2 is the I2C SDA pin and has a hardware pull-up, so
the LED can sit faintly lit when off - cosmetic, same as v1.)

A daemon thread polls the pin. On a rising edge it checks the live
settings - PIR enabled, cooldown since the last greeting, quiet
hours - and sets `trigger`. The engine watches that event from its
dwell loop, posts the greeting itself, and re-posts the interrupted
frame; this module never touches the board, so the engine stays
the only writer.

Fail-safe: if RPi.GPIO is missing or the pins cannot be claimed,
the watcher logs once and disables itself. The rotation is never
affected.
"""

import threading
import time
from datetime import datetime

import settings

PIR_PIN = 17  # BCM; BOARD pin 11 in the v1 code
LED_PIN = 2   # BCM; BOARD pin 3 in the v1 code

trigger = threading.Event()

_gpio = None
_led_state = None
_greeting_up = False
# None until the first greeting. time.monotonic() is seconds since
# boot, so starting at 0.0 would read as "greeted at boot" and mute
# the sensor for one cooldown after every reboot.
_last_greeting = None


def _quiet_now(cfg, now):
    """True when `now` falls inside the configured quiet hours."""
    start = str(cfg.get("pir_quiet_start", "") or "").strip()
    end = str(cfg.get("pir_quiet_end", "") or "").strip()
    if not start or not end:
        return False
    try:
        sh, sm = (int(part) for part in start.split(":"))
        eh, em = (int(part) for part in end.split(":"))
    except ValueError:
        return False
    if not (0 <= sh < 24 and 0 <= eh < 24 and 0 <= sm < 60
            and 0 <= em < 60):
        return False
    moment = now.hour * 60 + now.minute
    opens, closes = sh * 60 + sm, eh * 60 + em
    if opens == closes:
        return False
    if opens < closes:
        return opens <= moment < closes
    return moment >= opens or moment < closes  # window wraps midnight


def _drive_led(on):
    global _led_state
    if _gpio is None or _led_state == on:
        return
    try:
        _gpio.output(LED_PIN, _gpio.HIGH if on else _gpio.LOW)
        _led_state = on
    except Exception:
        pass


def led(on):
    """Engine hook: hold the LED on while the greeting is up."""
    global _greeting_up
    _greeting_up = bool(on)


def mark_greeted():
    """Engine hook: the greeting went up; start the cooldown."""
    global _last_greeting
    _last_greeting = time.monotonic()


def _watch():
    global _gpio
    try:
        from RPi import GPIO
    except Exception as exc:
        print(f"[vestametar] PIR off: RPi.GPIO unavailable ({exc})",
              flush=True)
        return
    try:
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(PIR_PIN, GPIO.IN)
        GPIO.setup(LED_PIN, GPIO.OUT)
    except Exception as exc:
        print(f"[vestametar] PIR off: GPIO setup failed ({exc})",
              flush=True)
        return
    _gpio = GPIO
    print("[vestametar] PIR watcher up (in GPIO17, LED GPIO2).",
          flush=True)
    last = 0
    while True:
        try:
            motion = GPIO.input(PIR_PIN)
        except Exception as exc:
            print(f"[vestametar] PIR off: read failed ({exc})",
                  flush=True)
            _drive_led(False)
            return
        _drive_led(bool(motion) or _greeting_up)
        if motion and not last:
            cfg = settings.load_config()
            try:
                cooldown = max(1, int(
                    cfg.get("pir_cooldown_minutes", 10) or 10)) * 60
            except (TypeError, ValueError):
                cooldown = 600
            if (cfg.get("pir_enabled", False)
                    and (_last_greeting is None
                         or time.monotonic() - _last_greeting >= cooldown)
                    and not _quiet_now(cfg, datetime.now())):
                trigger.set()
        last = motion
        time.sleep(0.2)


def start():
    threading.Thread(target=_watch, daemon=True).start()
