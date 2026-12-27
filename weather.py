"""METAR fetching, parsing, and flight-category logic.

All stations are fetched in ONE call to the aviationweather.gov API
(v1 fetched a separate file per airport from tgftp, which is gone).
Parsing uses python-metar, and the flight category is computed from the
report's STRUCTURED fields - the lowest broken/overcast layer and the
visibility value - instead of v1's word-position parsing of the English
summary, which misclassified boundary cases.
"""

import requests
from metar import Metar

AWC_URL = "https://aviationweather.gov/api/data/metar"
HEADERS = {"User-Agent": "VestaMETAR/2.0 (personal display)"}

# Flight category -> Vestaboard color code.
CAT_COLORS = {"VFR": 66, "MVFR": 67, "IFR": 63, "LIFR": 68}
NO_DATA_COLOR = 70  # black tile


def fetch_raw_metars(station_ids):
    """Return {station_id: raw METAR string} for the given stations."""
    ids = [s.strip().upper() for s in station_ids if s and s.strip()]
    if not ids:
        return {}
    resp = requests.get(
        AWC_URL,
        params={"ids": ",".join(ids), "format": "json"},
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()
    out = {}
    for item in resp.json():
        station = (item.get("icaoId") or "").upper()
        raw = item.get("rawOb") or ""
        if station and raw:
            out[station] = raw.strip()
    return out


def parse_metar(raw):
    """Parse a raw METAR string; None when it cannot be parsed."""
    if not raw:
        return None
    try:
        return Metar.Metar(raw)
    except Exception:
        return None


def _height_ft(value):
    """python-metar sky heights are distance objects; normalize to feet."""
    if value is None:
        return None
    try:
        return int(round(value.value("FT")))
    except Exception:
        pass
    try:
        return int(value)
    except Exception:
        return None


def sky_layers(obs):
    """[(cover, height_ft|None), ...] from a parsed report."""
    layers = []
    for entry in getattr(obs, "sky", []) or []:
        cover = str(entry[0]).upper()
        height = _height_ft(entry[1]) if len(entry) > 1 else None
        layers.append((cover, height))
    return layers


def ceiling_ft(obs):
    """Lowest broken/overcast/vertical-visibility layer, feet AGL.

    None means no ceiling (clear, few, or scattered only).
    """
    heights = [h for cover, h in sky_layers(obs)
               if cover in ("BKN", "OVC", "VV") and h is not None]
    return min(heights) if heights else None


def visibility_sm(obs):
    """Prevailing visibility in statute miles, or None."""
    vis = getattr(obs, "vis", None)
    if vis is None:
        return None
    try:
        return float(vis.value("SM"))
    except Exception:
        return None


def flight_category(obs):
    """FAA flight category from structured ceiling/visibility values.

    VFR:  ceiling > 3000 and vis > 5
    MVFR: ceiling 1000-3000 and/or vis 3-5
    IFR:  ceiling 500-<1000 and/or vis 1-<3
    LIFR: ceiling < 500 and/or vis < 1
    """
    if obs is None:
        return None
    ceil = ceiling_ft(obs)
    vis = visibility_sm(obs)
    if ceil is None and vis is None:
        return None
    ceil = ceil if ceil is not None else 99999
    vis = vis if vis is not None else 99.0
    if ceil < 500 or vis < 1:
        return "LIFR"
    if ceil < 1000 or vis < 3:
        return "IFR"
    if ceil <= 3000 or vis <= 5:
        return "MVFR"
    return "VFR"


def wind_parts(obs):
    """(direction_degrees|None, speed_kt, gust_kt|None, is_variable)."""
    if obs is None:
        return (None, 0, None, True)
    direction = None
    variable = False
    if getattr(obs, "wind_dir", None) is not None:
        try:
            direction = obs.wind_dir.value()
        except Exception:
            direction = None
        if direction is None:
            variable = True
        else:
            direction = int(round(direction))
    speed = 0
    if getattr(obs, "wind_speed", None) is not None:
        try:
            speed = int(round(obs.wind_speed.value("KT")))
        except Exception:
            speed = 0
    gust = None
    if getattr(obs, "wind_gust", None) is not None:
        try:
            gust = int(round(obs.wind_gust.value("KT")))
        except Exception:
            gust = None
    if speed == 0:
        direction = None  # calm: no meaningful direction
    return (direction, speed, gust, variable)


def build_context(station_ids):
    """Fetch and parse all stations.

    Returns {station: {"raw": str|None, "obs": Metar|None,
    "category": str|None}}.
    """
    raw_map = fetch_raw_metars(station_ids)
    ctx = {}
    for station in station_ids:
        station = station.strip().upper()
        if not station:
            continue
        raw = raw_map.get(station)
        obs = parse_metar(raw)
        ctx[station] = {
            "raw": raw,
            "obs": obs,
            "category": flight_category(obs),
        }
    return ctx
