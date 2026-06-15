"""Write a transformed layout back out.

The operations leave a flattened model of polygons by layer plus labels; this turns that back into a gdstk
library with a single cell and writes a GDS file. Round-tripping (write then load) returns the same layers,
areas, and labels.
"""
from __future__ import annotations
import argparse

import numpy as np

import load as _load


def to_library(layout, cell_name=None):
    """Build a single-cell gdstk Library from a Layout."""
    import gdstk

    lib = gdstk.Library("layerops")
    cell = lib.new_cell(cell_name or layout.name or "top")
    for (layer, datatype), polys in layout.polys.items():
        for p in polys:
            cell.add(gdstk.Polygon(np.asarray(p, float), layer=layer, datatype=datatype))
    for (layer, texttype), text, pos in layout.labels:
        cell.add(gdstk.Label(text, pos, layer=layer, texttype=texttype))
    return lib


def write_gds(layout, path, cell_name=None):
    """Write a Layout to a GDS file and return the path."""
    to_library(layout, cell_name).write_gds(path)
    return path


def _validate():
    import os, tempfile
    import merge

    layout = merge.merge(_load.from_gdstk_library(merge._build()))   # (1,0) area 7, (2,0) area 4

    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "out.gds")
        write_gds(layout, path)
        ok_file = os.path.exists(path) and os.path.getsize(path) > 0
        back = _load.from_gds(path)

    ok_layers = back.layers == layout.layers
    ok_area = abs(back.area_on((1, 0)) - 7.0) < 1e-9 and abs(back.area_on((2, 0)) - 4.0) < 1e-9

    for label, cond in [("gds written", ok_file), ("layers round-trip", ok_layers),
                        ("areas round-trip", ok_area)]:
        print(f"[{label}]  {'PASS' if cond else 'FAIL'}")
    print("RESULT:", "PASS" if all([ok_file, ok_layers, ok_area]) else "FAIL")


def main():
    ap = argparse.ArgumentParser(description="write a transformed layout to GDS")
    ap.add_argument("--validate", action="store_true")
    ap.parse_args(); _validate()


if __name__ == "__main__":
    main()
