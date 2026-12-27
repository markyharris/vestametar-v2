"""Decoded METAR: the main airport's weather in plain text lines."""

import frames
import weather

META = {
    "id": "decoded",
    "name": "Decoded METAR",
    "description": "Each main airport's METAR decoded into readable lines.",
    "order": 50,
}

_COVERS = {"FEW": "FEW", "SCT": "SCT", "BKN": "BKN", "OVC": "OVC",
           "VV": "VV", "SKC": "CLR", "CLR": "CLR", "NSC": "CLR"}


def _temp_text(value):
    if value is None:
        return "--"
    try:
        return f"{int(round(value.value('C')))}"
    except Exception:
        return "--"


def render(ctx, cfg, now):
    time_string = now.strftime("%I:%M%p")
    tag = "V2 " if cfg.get("version_tag") else ""
    out = []
    for station in cfg.get("airports", []):
        station = station.upper()
        entry = ctx.get(station)
        grid = frames.new_grid()
        if not entry or entry.get("obs") is None:
            frames.put_text(grid, 0, 0, f"{{70}}{station} NO DATA")
            out.append(grid)
            continue
        obs = entry["obs"]
        color = weather.CAT_COLORS.get(entry.get("category"),
                                     weather.NO_DATA_COLOR)
        tile = f"{{{color}}}"
        direction, speed, gust, variable = weather.wind_parts(obs)
        if speed == 0:
            wind_line = "WIND CALM"
        elif variable or direction is None:
            wind_line = f"WIND VRB AT {speed:02d} KT"
        else:
            wind_line = f"WIND {direction:03d} AT {speed:02d} KT"
            if gust:
                wind_line += f" G{gust:02d}"
        vis = weather.visibility_sm(obs)
        vis_text = "--" if vis is None else (
            str(int(vis)) if vis == int(vis) else f"{vis:g}")
        temp = _temp_text(getattr(obs, "temp", None))
        dewpt = _temp_text(getattr(obs, "dewpt", None))
        alt_text = "--.--"
        press = getattr(obs, "press", None)
        if press is not None:
            try:
                alt_text = f"{press.value('IN'):.2f}"
            except Exception:
                pass
        sky_parts = []
        for cover_raw, height in weather.sky_layers(obs):
            cover = _COVERS.get(cover_raw, cover_raw[:3])
            if height is not None:
                sky_parts.append(f"{cover}{height // 100:03d}")
            else:
                sky_parts.append(cover)
        sky_line = " ".join(sky_parts) if sky_parts else "SKY CLEAR"
        ceil = weather.ceiling_ft(obs)
        ceil_text = "NONE" if ceil is None else str(ceil)
        lines = [
            f"{tile}{tag}{station} {time_string}",
            f"{tile}{wind_line}",
            f"{tile}VIS {vis_text} SM TEMP {temp}C",
            f"{tile}DEWPT {dewpt}C ALT {alt_text}",
            f"{tile}{sky_line}",
            f"{tile}CAT {entry.get('category') or '----'} "
            f"CEIL {ceil_text}",
        ]
        for row, line in enumerate(lines):
            frames.put_text(grid, row, 0, line[:40])
        out.append(grid)
    return out
