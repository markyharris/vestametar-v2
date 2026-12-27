"""Raw METAR string, led by a flight-category color tile."""

import frames
import weather

META = {
    "id": "raw_metar",
    "name": "Raw METAR",
    "description": "The raw METAR text for each main airport, with a "
                   "flight-category color tile.",
    "order": 10,
}


def render(ctx, cfg, now):
    time_string = now.strftime("%I:%M%p")
    prefix = "V2 " if cfg.get("version_tag") else ""
    out = []
    for station in cfg.get("airports", []):
        station = station.upper()
        entry = ctx.get(station)
        grid = frames.new_grid()
        if not entry or not entry.get("raw"):
            frames.put_text(grid, 0, 0, f"{{70}}{station} NO DATA")
            out.append(grid)
            continue
        color = weather.CAT_COLORS.get(entry.get("category"),
                                     weather.NO_DATA_COLOR)
        text = f"{prefix}{time_string}-{{{color}}}{entry['raw']}"
        for row, line in enumerate(frames.wrap_text(text)[:frames.ROWS]):
            frames.put_text(grid, row, 0, line)
        out.append(grid)
    return out
