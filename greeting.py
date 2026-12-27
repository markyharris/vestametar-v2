"""PIR greeting frames.

Time-aware salutation with a color bar above and below, in the
layout drafted Dec 27, 2026: morning green, afternoon yellow,
evening blue, bars on rows 1 and 4 spanning columns 2-19. The
second line rotates through a few phrasings so repeated walk-ins
do not always show the same words.
"""

import itertools

import frames

# (first hour of the period, salutation, bar color, second lines).
# Evening wraps past midnight: before 05:00 is still evening.
_PERIODS = (
    (5, "GOOD MORNING", "green",
     ("WELCOME IN, MARK", "GOOD TO SEE YOU", "WELCOME HOME")),
    (12, "GOOD AFTERNOON", "yellow",
     ("GOOD TO SEE YOU", "WELCOME HOME", "WELCOME IN, MARK")),
    (17, "GOOD EVENING", "blue",
     ("WELCOME HOME", "GOOD TO SEE YOU", "WELCOME IN, MARK")),
)

_counter = itertools.count()


def _period(hour):
    chosen = _PERIODS[-1]  # evening, for the hours before 05:00
    for period in _PERIODS:
        if hour >= period[0]:
            chosen = period
    return chosen[1], chosen[2], chosen[3]


def render(now):
    """The greeting frame for the given datetime."""
    salutation, color, lines = _period(now.hour)
    grid = frames.new_grid()
    bar = frames.COLORS[color]
    for col in range(2, 20):
        grid[1][col] = bar
        grid[4][col] = bar
    frames.put_centered(grid, 2, salutation)
    frames.put_centered(grid, 3, lines[next(_counter) % len(lines)])
    return grid
