"""Command-line entry point: apply layer operations to a GDS and write the result.

    python cli.py in.gds --spec spec.json -o out.gds

The spec is a JSON object; the operations are applied in order remap, then keep/drop, then merge:

    {"map": {"1/0": "5/0"}, "drop": ["2/0"], "merge": true}

Layers are written as "layer/datatype" (or just "layer" for datatype 0). "merge" is true for every layer or a
list of layers. A gdsfactory Component can be processed through the Python API: write.write_gds(merge.merge(...)).
"""
from __future__ import annotations
import argparse
import json
import os

import load
import remap
import sieve
import merge
import write


def _parse_layer(x):
    if isinstance(x, str):
        parts = x.split("/")
        return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
    t = tuple(int(v) for v in x)
    return (t[0], 0) if len(t) == 1 else (t[0], t[1])


def apply_spec(layout, spec):
    """Apply remap, then keep/drop, then merge, as present in the spec."""
    if "map" in spec:
        layout = remap.remap(layout, {_parse_layer(k): _parse_layer(v) for k, v in spec["map"].items()})
    if "keep" in spec and "drop" in spec:
        raise SystemExit("layerops: the spec has both 'keep' and 'drop'; use one")
    if "keep" in spec:
        layout = sieve.sieve(layout, keep=[_parse_layer(k) for k in spec["keep"]])
    elif "drop" in spec:
        layout = sieve.sieve(layout, drop=[_parse_layer(k) for k in spec["drop"]])
    if spec.get("merge"):
        m = spec["merge"]
        layers = None if m is True else [_parse_layer(k) for k in m]
        layout = merge.merge(layout, layers=layers)
    return layout


def run(source, spec, out_path):
    """Apply a spec to a GDS file (or Component) and write the result GDS."""
    if isinstance(source, str):
        if not os.path.exists(source):
            raise SystemExit(f"layerops: input file not found: {source}")
        layout = load.from_gds(source)
    else:
        layout = load.from_component(source)
    result = apply_spec(layout, spec)
    write.write_gds(result, out_path)
    return {"out": out_path, "layers": sorted(result.layers)}


def _validate():
    import tempfile

    spec = {"map": {"1/0": "3/0"}, "merge": True}
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "in.gds")
        merge._build().write_gds(src)                       # overlapping rects on (1,0) + a rect on (2,0)
        out = os.path.join(d, "out.gds")
        run(src, spec, out)
        back = load.from_gds(out)
        ok_layers = back.layers == {(3, 0), (2, 0)}         # (1,0) remapped to (3,0)
        ok_merged = len(back.polys[(3, 0)]) == 1 and abs(back.area_on((3, 0)) - 7.0) < 1e-9

    for label, cond in [("remap + merge applied", ok_layers), ("merged area on new layer", ok_merged)]:
        print(f"[{label}]  {'PASS' if cond else 'FAIL'}")
    print("RESULT:", "PASS" if all([ok_layers, ok_merged]) else "FAIL")


def main():
    ap = argparse.ArgumentParser(description="layerops - GDS layer remap / filter / merge")
    ap.add_argument("layout", nargs="?", help="input GDS file")
    ap.add_argument("--spec", help="JSON spec file (map / keep / drop / merge)")
    ap.add_argument("-o", "--out", default="out.gds", help="output GDS file")
    ap.add_argument("--validate", action="store_true")
    args = ap.parse_args()
    if args.validate:
        _validate(); return
    if not args.layout or not args.spec:
        ap.error("provide an input GDS and --spec, or --validate")
    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)
    out = run(args.layout, spec, args.out)
    print(f"wrote {out['out']} (layers {out['layers']})")


if __name__ == "__main__":
    main()
