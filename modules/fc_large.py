"""Flight category in big letters, with airport and time on the top row.

v1 mutated the shared artwork arrays while stamping the airport/time,
which corrupted later frames; v2 stamps into a fresh copy every time.
"""

import frames
import weather

META = {
    "id": "fc_large",
    "name": "Flight Category (Large)",
    "description": "Each main airport's flight category in big letters.",
    "order": 40,
}


def render(ctx, cfg, now):
    time_string = now.strftime("%I:%M%p")
    out = []
    for station in cfg.get("airports", []):
        station = station.upper()
        entry = ctx.get(station)
        category = entry.get("category") if entry else None
        if not category:
            grid = frames.new_grid(weather.NO_DATA_COLOR)
            frames.put_text(grid, 2, 2, f"{station} NO DATA")
            if cfg.get("version_tag"):
                frames.stamp_codes(grid, 0, 0,
                                   frames.text_to_codes("V2"))
            out.append(grid)
            continue
        grid = frames.category_grid(category)
        label = f"{station}-{time_string}"
        codes = frames.text_to_codes(label)[:frames.COLS - 5]
        frames.stamp_codes(grid, 0, 5, codes)
        if cfg.get("version_tag"):
            frames.stamp_codes(grid, 0, 0, frames.text_to_codes("V2"))
        out.append(grid)
    return out
