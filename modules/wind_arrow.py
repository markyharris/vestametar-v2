"""Big wind arrow on a flight-category color field.

The arrow points where the wind is blowing TO; speed and direction are
shown as stacked text on either side, as in v1.
"""

import frames
import weather

META = {
    "id": "wind_arrow",
    "name": "Wind Arrow (Large)",
    "description": "Each main airport's wind as a big arrow with speed "
                   "and direction, on its flight-category color.",
    "order": 60,
}


def render(ctx, cfg, now):
    time_string = now.strftime("%I:%M%p")
    out = []
    for station in cfg.get("airports", []):
        station = station.upper()
        entry = ctx.get(station)
        color = weather.NO_DATA_COLOR
        direction, speed, _gust, variable = (None, 0, None, True)
        if entry and entry.get("obs") is not None:
            color = weather.CAT_COLORS.get(entry.get("category"),
                                         weather.NO_DATA_COLOR)
            direction, speed, _gust, variable = weather.wind_parts(
                entry["obs"])
        grid = frames.new_grid(color)
        for row in range(frames.ROWS):
            for col in range(2, 20):
                grid[row][col] = 0
        arrow = frames.arrow_for_degrees(
            None if (variable or speed == 0) else direction)
        frames.paste(grid, arrow, 1, 8)
        label = f"{station}-{time_string}"
        codes = frames.text_to_codes(label)[:frames.COLS - 6]
        frames.stamp_codes(grid, 0, 6, codes)
        if cfg.get("version_tag"):
            frames.stamp_codes(grid, 0, 0, frames.text_to_codes("V2"))
        frames.put_text(grid, 2, 3, f"{speed:02d}")
        frames.put_text(grid, 3, 3, "KTS")
        dir_text = "VRB" if (variable or direction is None) \
            else f"{direction:03d}"
        frames.put_text(grid, 2, 15, dir_text)
        frames.put_text(grid, 3, 15, "DEG")
        out.append(grid)
    return out
