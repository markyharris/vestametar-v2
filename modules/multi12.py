"""Twelve-airport flight-category tiles with a legend."""

import frames
import weather

META = {
    "id": "multi12",
    "name": "12-Airport Categories",
    "description": "Up to twelve list airports, each with its "
                   "flight-category color tile.",
    "order": 30,
}


def render(ctx, cfg, now):
    time_string = now.strftime("%I:%M%p")
    stations = [s.upper() for s in cfg.get("airports_fc", [])][:12]
    grid = frames.new_grid()
    header = "{70}V2 METARS" if cfg.get("version_tag") \
        else "{70}AIRPORT METARS"
    frames.put_text(grid, 0, 0, header)
    frames.put_text(grid, 0, 16, time_string[-6:])
    for i, station in enumerate(stations):
        entry = ctx.get(station)
        color = weather.NO_DATA_COLOR
        if entry:
            color = weather.CAT_COLORS.get(entry.get("category"),
                                         weather.NO_DATA_COLOR)
        row = 1 + i // 3
        col = (i % 3) * 7
        frames.put_text(grid, row, col, f"{{{color}}}{station} ")
    frames.put_text(grid, 5, 0, "{66}VFR {67}MVFR {63}IFR {68}LIFR")
    return [grid]
