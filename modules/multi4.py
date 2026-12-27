"""Four-airport detail: wind, speed, visibility, and sky per station.

Each station gets a 5-wide column (category tile + 4 characters); the
current time runs down the right edge, as in v1.
"""

import frames
import weather

META = {
    "id": "multi4",
    "name": "4-Airport Detail",
    "description": "First four list airports with wind direction/speed, "
                   "visibility, and sky condition.",
    "order": 20,
}


def _vis_text(obs):
    vis = weather.visibility_sm(obs)
    if vis is None:
        return "---"
    frac = {0.25: "1/4", 0.5: "1/2", 0.75: "3/4"}
    if vis in frac:
        return frac[vis]
    if vis >= 10:
        return "10+"
    return str(int(vis)) if vis == int(vis) else f"{vis:.1f}"[:3]


def _station_block(ctx, station):
    entry = ctx.get(station)
    if not entry or entry.get("obs") is None:
        return (weather.NO_DATA_COLOR, [station, "---@", "--KT", "---M",
                                      "    ", "    "])
    obs = entry["obs"]
    color = weather.CAT_COLORS.get(entry.get("category"),
                                 weather.NO_DATA_COLOR)
    direction, speed, _gust, variable = weather.wind_parts(obs)
    dir_text = "VRB" if (variable or direction is None) else f"{direction:03d}"
    layers = weather.sky_layers(obs)
    if layers:
        cover = layers[0][0][:3]
        height = layers[0][1]
        height_text = f"{height:04d}" if height is not None else "    "
    else:
        cover, height_text = "CLR", "    "
    rows = [
        station[:4],
        f"{dir_text}@",
        f"{speed:02d}KT",
        f"{_vis_text(obs)}M",
        f"{cover} ",
        height_text,
    ]
    return (color, rows)


def render(ctx, cfg, now):
    time_string = now.strftime("%I:%M%p")
    stations = [s.upper() for s in cfg.get("airports_fc", [])][:4]
    while len(stations) < 4:
        stations.append("")
    grid = frames.new_grid()
    for i, station in enumerate(stations):
        if not station:
            continue
        color, rows = _station_block(ctx, station)
        col = i * 5
        for row, text in enumerate(rows):
            frames.put_text(grid, row, col, f"{{{color}}}{text}")
    for row in range(frames.ROWS):
        frames.put_text(grid, row, 20, "{70}")
        if row < len(time_string):
            frames.put_text(grid, row, 21, time_string[row])
    if cfg.get("version_tag"):
        frames.put_text(grid, 0, 20, "V")
        frames.put_text(grid, 1, 20, "2")
    return [grid]
