"""Load a GDS file or a gdsfactory Component into the model the layer operations work on: polygons grouped by
(layer, datatype), the labels, and the bounding box. The top cell is flattened first, so the operations act on
a single level of geometry and the output is a single-cell GDS.

A library built directly with gdstk is the robust path used in the tests.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Layout:
    polys: dict = field(default_factory=dict)      # {(layer, datatype): [ (N, 2) point arrays ]}
    labels: list = field(default_factory=list)     # [((layer, texttype), text, (x, y))]
    name: str = "top"

    @property
    def layers(self):
        return set(self.polys)

    def area_on(self, layer):
        """Summed (not unioned) polygon area on one layer, by the shoelace formula."""
        total = 0.0
        for p in self.polys.get(layer, []):
            x, y = p[:, 0], p[:, 1]
            total += 0.5 * abs(float(x @ np.roll(y, -1) - np.roll(x, -1) @ y))
        return total


def from_gdstk_library(lib):
    tops = lib.top_level() if hasattr(lib, "top_level") else []
    top = tops[0] if tops else (lib.cells[0] if lib.cells else None)
    if top is None:
        return Layout({}, [], "top")
    top.flatten()
    polys = {}
    for p in top.polygons:
        polys.setdefault((int(p.layer), int(p.datatype)), []).append(np.asarray(p.points, float))
    labels = [((int(la.layer), int(getattr(la, "texttype", 0))), str(la.text),
               (float(la.origin[0]), float(la.origin[1]))) for la in top.labels]
    return Layout(polys, labels, top.name)


def from_gds(path):
    import gdstk
    return from_gdstk_library(gdstk.read_gds(path))


def from_component(component):
    cell = getattr(component, "_cell", None)
    if cell is not None and getattr(cell, "library", None) is not None:
        return from_gdstk_library(cell.library)
    import tempfile, os
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "c.gds")
        component.write_gds(path)
        return from_gds(path)


def _build_demo_library():
    import gdstk
    lib = gdstk.Library("demo")
    inner = lib.new_cell("inner")
    inner.add(gdstk.rectangle((0, 0), (2, 2), layer=1, datatype=0))
    top = lib.new_cell("top")
    top.add(gdstk.Reference(inner, (0, 0)))
    top.add(gdstk.rectangle((0, 0), (4, 4), layer=2, datatype=0))
    top.add(gdstk.Label("t", (1, 1), layer=10, texttype=0))
    return lib


def _validate():
    layout = from_gdstk_library(_build_demo_library())

    ok_layers = layout.layers == {(1, 0), (2, 0)}              # flatten brought 'inner' rect (1,0) up
    ok_area = abs(layout.area_on((1, 0)) - 4.0) < 1e-9 and abs(layout.area_on((2, 0)) - 16.0) < 1e-9
    ok_labels = layout.labels == [((10, 0), "t", (1.0, 1.0))]

    for label, cond in [("layers flattened", ok_layers), ("areas by layer", ok_area),
                        ("labels kept", ok_labels)]:
        print(f"[{label}]  {'PASS' if cond else 'FAIL'}")
    print("RESULT:", "PASS" if all([ok_layers, ok_area, ok_labels]) else "FAIL")


def main():
    ap = argparse.ArgumentParser(description="load a GDS / Component into the layerops model")
    ap.add_argument("--validate", action="store_true")
    ap.parse_args(); _validate()


if __name__ == "__main__":
    main()
