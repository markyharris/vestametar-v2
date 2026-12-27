"""Module registry.

Every file in this package that defines ``META`` and ``render`` is a
display module. The registry auto-discovers them, sorted by
``META["order"]``; the web admin builds its checkboxes from the same
list, so adding a module means dropping in one new file - no other
code changes.

A module's ``render(ctx, cfg, now)`` returns a list of 6x22 frames
(see frames.py). ``ctx`` is the METAR context from weather.build_context,
``cfg`` the current settings dict, ``now`` a local datetime.
"""

import importlib
import pkgutil
from pathlib import Path


def _discover():
    found = []
    for info in pkgutil.iter_modules([str(Path(__file__).parent)]):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        meta = getattr(module, "META", None)
        render = getattr(module, "render", None)
        if meta and callable(render):
            found.append(module)
    found.sort(key=lambda m: m.META.get("order", 99))
    return found


MODULES = _discover()


def get_module(module_id):
    for module in MODULES:
        if module.META["id"] == module_id:
            return module
    return None


def module_metas():
    return [m.META for m in MODULES]
