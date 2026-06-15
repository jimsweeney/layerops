"""Apply a layer-op spec to a small layout and print the layers before and after.

Run from the repo root:  python examples/quickstart.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gdstk

import load
import cli


def _demo():
    lib = gdstk.Library("demo")
    c = lib.new_cell("c")
    c.add(gdstk.rectangle((0, 0), (2, 2), layer=1))       # two overlapping rects on layer 1
    c.add(gdstk.rectangle((1, 1), (3, 3), layer=1))
    c.add(gdstk.rectangle((10, 10), (12, 12), layer=2))   # a rect on layer 2
    return load.from_gdstk_library(lib)


def _summary(layout):
    return {f"{lay}/{dt}": (len(p), round(layout.area_on((lay, dt)), 1))
            for (lay, dt), p in sorted(layout.polys.items())}


def main():
    before = _demo()
    print("before (layer: polygons, area):", _summary(before))

    # remap layer 1 to layer 5, then union overlapping polygons on every layer.
    after = cli.apply_spec(before, {"map": {"1/0": "5/0"}, "merge": True})
    print("after  (layer: polygons, area):", _summary(after))


if __name__ == "__main__":
    main()
