"""Random full-screen graphics in Vestaboard color tiles.

One graphic per appearance, chosen at random (never the same one
twice in a row). The artwork is drawn as 6x22 character maps:
R/O/Y/G/B/V/W are the color tiles, K is a black tile, . is blank.
"""

import random

import frames

META = {
    "id": "graphics",
    "name": "Graphics",
    "description": "A random full-screen graphic: flag, smiley, heart, "
                   "tree, lightning or airplane.",
    "order": 75,
    "group": "content",
}

_TILES = {
    ".": 0,
    "R": frames.COLORS["red"],
    "O": frames.COLORS["orange"],
    "Y": frames.COLORS["yellow"],
    "G": frames.COLORS["green"],
    "B": frames.COLORS["blue"],
    "V": frames.COLORS["violet"],
    "W": frames.COLORS["white"],
    "K": frames.COLORS["black"],
}

ART = {
    "flag": [
        "BWBWBWBWBRRRRRRRRRRRRR",
        "WBWBWBWBWWWWWWWWWWWWWW",
        "BWBWBWBWBRRRRRRRRRRRRR",
        "WWWWWWWWWWWWWWWWWWWWWW",
        "RRRRRRRRRRRRRRRRRRRRRR",
        "WWWWWWWWWWWWWWWWWWWWWW",
    ],
    "smiley": [
        ".......YYYYYY.........",
        ".....YYYYYYYYYY.......",
        ".....YYKYYYYKYY.......",
        ".....YKYYYYYYKY.......",
        ".....YYKKKKKKYY.......",
        "......YYYYYYYY........",
    ],
    "heart": [
        "...RRRR...RRRR........",
        "..RRRRRRRRRRRRR.......",
        "..RRRRRRRRRRRRR.......",
        "...RRRRRRRRRRR........",
        ".....RRRRRRR..........",
        "........R.............",
    ],
    "tree": [
        "..........Y...........",
        ".........GGG..........",
        "........GGYGG.........",
        ".......GGRGGGG........",
        "......GGGGOGGGG.......",
        "....W....OOO....W.....",
    ],
    "lightning": [
        "BBBBBBBBBBBBBYYYYBBBBB",
        "BBBBBBBBBBBYYYYBBBBBBB",
        "BBBBBBBBBYYYYYBBBBBBBB",
        "BBBBBBBBYYYBBBBBBBBBBB",
        "BBBBBBBYYYBBBBBBBBBBBB",
        "BBBBBBYYBBBBBBBBBBBBBB",
    ],
    "airplane": [
        "..........WW......Y...",
        "..........WW..........",
        ".WWWWWWWWWWWWWWWWWWWW.",
        "..........WW..........",
        ".........WWWW.........",
        "..WWW.....WW..........",
    ],
}

_last = {"name": None}


def _grid(rows):
    return [[_TILES[ch] for ch in row] for row in rows]


def render(ctx, cfg, now):
    names = [name for name in ART if name != _last["name"]]
    name = random.choice(names)
    _last["name"] = name
    return [_grid(ART[name])]
