"""Vestaboard frame helpers: character codes, grids, and artwork.

A frame is a 6x22 grid of Vestaboard character codes. Text helpers accept
inline color tokens in the form ``{63}`` which occupy a single cell.

The big flight-category artwork and the wind-arrow glyphs are carried
over from VestaMETAR v1 (Mark Harris, 2023).
"""

import copy
import re

ROWS = 6
COLS = 22

# Vestaboard character codes (letters are the same glyph upper or lower).
CHAR_CODES = {
    " ": 0,
    "a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "f": 6, "g": 7, "h": 8,
    "i": 9, "j": 10, "k": 11, "l": 12, "m": 13, "n": 14, "o": 15,
    "p": 16, "q": 17, "r": 18, "s": 19, "t": 20, "u": 21, "v": 22,
    "w": 23, "x": 24, "y": 25, "z": 26,
    "1": 27, "2": 28, "3": 29, "4": 30, "5": 31, "6": 32, "7": 33,
    "8": 34, "9": 35, "0": 36,
    "!": 37, "@": 38, "#": 39, "$": 40, "(": 41, ")": 42, "-": 44,
    "+": 46, "&": 47, "=": 48, ";": 49, ":": 50, "'": 52, '"': 53,
    "%": 54, ",": 55, ".": 56, "/": 59, "?": 60, "°": 62,
}

COLORS = {
    "red": 63, "orange": 64, "yellow": 65, "green": 66, "blue": 67,
    "violet": 68, "white": 69, "black": 70, "filled": 71,
}

_TOKEN_RE = re.compile(r"\{(\d{1,2})\}")


def new_grid(fill=0):
    return [[fill] * COLS for _ in range(ROWS)]


def text_to_codes(text):
    """Convert a string (with optional {NN} tokens) to character codes."""
    codes = []
    pos = 0
    for match in _TOKEN_RE.finditer(text):
        for ch in text[pos:match.start()]:
            codes.append(CHAR_CODES.get(ch.lower(), 0))
        codes.append(int(match.group(1)))
        pos = match.end()
    for ch in text[pos:]:
        codes.append(CHAR_CODES.get(ch.lower(), 0))
    return codes


def text_width(text):
    return len(text_to_codes(text))


def put_text(grid, row, col, text):
    """Write text into the grid at (row, col). Returns the next column."""
    for code in text_to_codes(text):
        if 0 <= row < ROWS and 0 <= col < COLS:
            grid[row][col] = code
        col += 1
    return col


def put_centered(grid, row, text):
    col = max(0, (COLS - text_width(text)) // 2)
    return put_text(grid, row, col, text)


def stamp_codes(grid, row, col, codes):
    for i, code in enumerate(codes):
        if 0 <= row < ROWS and 0 <= col + i < COLS:
            grid[row][col + i] = code
    return col + len(codes)


def wrap_text(text, width=COLS):
    """Word-wrap plain text (tokens count as one cell) to a list of lines."""
    lines = []
    current = ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if text_width(trial) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


_QUOTE_FIXES = (
    ("‘", "'"), ("’", "'"), ("‚", "'"), ("‛", "'"),
    ("“", '"'), ("”", '"'), ("„", '"'),
    ("–", "-"), ("—", "-"), ("…", "..."),
)


def sanitize(text):
    """Reduce arbitrary text to Vestaboard-safe characters.

    The v1 content programs did this with unidecode plus a curly-quote
    pass; keep both, with a stdlib fallback when unidecode is absent.
    """
    if not text:
        return ""
    text = str(text)
    for bad, good in _QUOTE_FIXES:
        text = text.replace(bad, good)
    try:
        from unidecode import unidecode
        text = unidecode(text)
    except Exception:
        import unicodedata
        text = unicodedata.normalize("NFKD", text)
        text = text.encode("ascii", "ignore").decode("ascii")
    return " ".join(text.split())


def paginate(header, body):
    """Frames for a header plus body text.

    Header and body flow together as one wrapped text stream (the way
    the v1 programs posted them), split into 6-row pages (the v1
    programs paged long items the same way, 30 seconds a page). If the
    last page would carry a single dangling line, one line is pulled
    down from the page before so it never sits alone.
    """
    lines = wrap_text(f"{header} {body}" if body else header)
    chunks = [lines[i:i + ROWS] for i in range(0, len(lines), ROWS)]
    if not chunks:
        chunks = [[]]
    if len(chunks) > 1 and len(chunks[-1]) == 1 and len(chunks[-2]) > 1:
        chunks[-1].insert(0, chunks[-2].pop())
    pages = []
    for chunk in chunks:
        grid = new_grid()
        for row, line in enumerate(chunk):
            put_text(grid, row, 0, line)
        pages.append(grid)
    return pages


# ---------------------------------------------------------------- artwork
# Big flight-category letters (v1 artwork). Background = category color,
# letters in white (69).

CATEGORY_ART = {
    "VFR": [
        [66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66, 66],
        [66, 66, 66, 69, 69, 66, 69, 69, 66, 69, 69, 69, 69, 66, 69, 69, 69, 69, 66, 66, 66, 66],
        [66, 66, 66, 69, 69, 66, 69, 69, 66, 69, 69, 66, 66, 66, 69, 69, 66, 69, 69, 66, 66, 66],
        [66, 66, 66, 69, 69, 66, 69, 69, 66, 69, 69, 69, 69, 66, 69, 69, 69, 69, 66, 66, 66, 66],
        [66, 66, 66, 66, 69, 66, 69, 66, 66, 69, 69, 66, 66, 66, 69, 69, 66, 69, 66, 66, 66, 66],
        [66, 66, 66, 66, 66, 69, 66, 66, 66, 69, 69, 66, 66, 66, 69, 69, 66, 66, 69, 66, 66, 66],
    ],
    "MVFR": [
        [67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67],
        [69, 67, 67, 67, 69, 67, 69, 69, 67, 69, 69, 67, 69, 69, 69, 69, 67, 69, 69, 69, 69, 67],
        [69, 69, 67, 69, 69, 67, 69, 69, 67, 69, 69, 67, 69, 69, 67, 67, 67, 69, 69, 67, 69, 69],
        [69, 67, 69, 67, 69, 67, 69, 69, 67, 69, 69, 67, 69, 69, 69, 69, 67, 69, 69, 69, 69, 67],
        [69, 67, 67, 67, 69, 67, 67, 69, 67, 69, 67, 67, 69, 69, 67, 67, 67, 69, 69, 67, 69, 67],
        [69, 67, 67, 67, 69, 67, 67, 67, 69, 67, 67, 67, 69, 69, 67, 67, 67, 69, 69, 67, 67, 69],
    ],
    "IFR": [
        [63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63, 63],
        [63, 63, 63, 69, 69, 69, 69, 63, 69, 69, 69, 69, 63, 69, 69, 69, 69, 63, 63, 63, 63, 63],
        [63, 63, 63, 63, 69, 69, 63, 63, 69, 69, 63, 63, 63, 69, 69, 63, 69, 69, 63, 63, 63, 63],
        [63, 63, 63, 63, 69, 69, 63, 63, 69, 69, 69, 69, 63, 69, 69, 69, 69, 63, 63, 63, 63],
        [63, 63, 63, 63, 69, 69, 63, 63, 69, 69, 63, 63, 63, 69, 69, 63, 69, 63, 63, 63, 63, 63],
        [63, 63, 63, 69, 69, 69, 69, 63, 69, 69, 63, 63, 63, 69, 69, 63, 63, 69, 63, 63, 63, 63],
    ],
    "LIFR": [
        [68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68, 68],
        [68, 69, 69, 68, 68, 68, 69, 69, 69, 69, 68, 69, 69, 69, 69, 68, 69, 69, 69, 69, 68, 68],
        [68, 69, 69, 68, 68, 68, 68, 69, 69, 68, 68, 69, 69, 68, 68, 68, 69, 69, 68, 69, 69, 68],
        [68, 69, 69, 68, 68, 68, 68, 69, 69, 68, 68, 69, 69, 69, 69, 68, 69, 69, 69, 69, 68, 68],
        [68, 69, 69, 68, 68, 68, 68, 69, 69, 68, 68, 69, 69, 68, 68, 68, 69, 69, 68, 69, 68, 68],
        [68, 69, 69, 69, 69, 68, 69, 69, 69, 69, 68, 69, 69, 68, 68, 68, 69, 69, 68, 68, 69, 68],
    ],
}


def category_grid(category):
    """A fresh copy of the big-letter art for a flight category."""
    art = CATEGORY_ART.get(category)
    return copy.deepcopy(art) if art else new_grid()


# Wind arrows (v1 glyphs): 5x5, white (69) on transparent (0).
# The arrow points where the wind is blowing TO.
_ARROW_A = [  # from the north, pointing down
    [0, 0, 69, 0, 0],
    [0, 0, 69, 0, 0],
    [69, 0, 69, 0, 69],
    [0, 69, 69, 69, 0],
    [0, 0, 69, 0, 0],
]
_ARROW_B = [  # from the north-east, pointing lower-left
    [0, 0, 0, 0, 69],
    [0, 0, 0, 69, 0],
    [69, 0, 69, 0, 0],
    [69, 69, 0, 0, 0],
    [69, 69, 69, 0, 0],
]
_ARROW_C = [  # from the east, pointing left
    [0, 0, 69, 0, 0],
    [0, 69, 0, 0, 0],
    [69, 69, 69, 69, 69],
    [0, 69, 0, 0, 0],
    [0, 0, 69, 0, 0],
]
_ARROW_D = [  # from the south-east, pointing upper-left
    [69, 69, 69, 0, 0],
    [69, 69, 0, 0, 0],
    [69, 0, 69, 0, 0],
    [0, 0, 0, 69, 0],
    [0, 0, 0, 0, 69],
]
_ARROW_E = [  # from the south, pointing up
    [0, 0, 69, 0, 0],
    [0, 69, 69, 69, 0],
    [69, 0, 69, 0, 69],
    [0, 0, 69, 0, 0],
    [0, 0, 69, 0, 0],
]
_ARROW_F = [  # from the south-west, pointing upper-right
    [0, 0, 69, 69, 69],
    [0, 0, 0, 69, 69],
    [0, 0, 69, 0, 69],
    [0, 69, 0, 0, 0],
    [69, 0, 0, 0, 0],
]
_ARROW_G = [  # from the west, pointing right
    [0, 0, 69, 0, 0],
    [0, 0, 0, 69, 0],
    [69, 69, 69, 69, 69],
    [0, 0, 0, 69, 0],
    [0, 0, 69, 0, 0],
]
_ARROW_H = [  # from the north-west, pointing lower-right
    [69, 0, 0, 0, 0],
    [0, 69, 0, 0, 0],
    [0, 0, 69, 0, 69],
    [0, 0, 0, 69, 69],
    [0, 0, 69, 69, 69],
]
ARROW_GENERIC = [  # calm / variable
    [0, 0, 69, 0, 0],
    [0, 69, 69, 69, 0],
    [69, 69, 69, 69, 69],
    [0, 69, 69, 69, 0],
    [0, 0, 69, 0, 0],
]

_ARROWS_8 = [_ARROW_A, _ARROW_B, _ARROW_C, _ARROW_D,
             _ARROW_E, _ARROW_F, _ARROW_G, _ARROW_H]


def arrow_for_degrees(degrees):
    """5x5 arrow glyph for a wind FROM direction in degrees.

    Returns the generic glyph for calm/variable (degrees is None).
    """
    if degrees is None:
        return ARROW_GENERIC
    sector = int(((degrees % 360) + 22.5) // 45) % 8
    return _ARROWS_8[sector]


def paste(grid, glyph, top, left):
    """Paste a small glyph grid into a frame at (top, left)."""
    for r, row in enumerate(glyph):
        for c, code in enumerate(row):
            if 0 <= top + r < ROWS and 0 <= left + c < COLS:
                grid[top + r][left + c] = code


_ASCII = {0: " "}
for _i in range(26):
    _ASCII[1 + _i] = chr(ord("A") + _i)
for _i, _d in enumerate("1234567890"):
    _ASCII[27 + _i] = _d
_ASCII.update({37: "!", 38: "@", 39: "#", 40: "$", 41: "(", 42: ")",
               44: "-", 46: "+", 47: "&", 48: "=", 49: ";", 50: ":",
               52: "'", 53: '"', 54: "%", 55: ",", 56: ".", 59: "/",
               60: "?", 62: "°",
               63: "R", 64: "O", 65: "Y", 66: "G", 67: "B", 68: "V",
               69: "W", 70: "K", 71: "#"})


def grid_to_ascii(grid):
    """Render a frame as text (letters stand in for color tiles)."""
    return "\n".join("".join(_ASCII.get(code, "?") for code in row)
                     for row in grid)
