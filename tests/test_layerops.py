"""Test suite for layerops."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import load
import remap
import sieve
import merge
import write
import cli


def test_load_demo():
    layout = load.from_gdstk_library(load._build_demo_library())
    assert layout.layers == {(1, 0), (2, 0)}
    assert abs(layout.area_on((1, 0)) - 4.0) < 1e-9
    assert abs(layout.area_on((2, 0)) - 16.0) < 1e-9
    assert layout.labels == [((10, 0), "t", (1.0, 1.0))]


def test_remap():
    layout = load.from_gdstk_library(load._build_demo_library())
    moved = remap.remap(layout, {(1, 0): (5, 0)})
    assert moved.layers == {(5, 0), (2, 0)} and abs(moved.area_on((5, 0)) - 4.0) < 1e-9
    collapsed = remap.remap(layout, {(1, 0): (2, 0)})
    assert collapsed.layers == {(2, 0)} and abs(collapsed.area_on((2, 0)) - 20.0) < 1e-9


def test_sieve():
    layout = load.from_gdstk_library(load._build_demo_library())
    assert sieve.sieve(layout, keep=[(1, 0)]).layers == {(1, 0)}
    assert sieve.sieve(layout, drop=[(2, 0)]).layers == {(1, 0)}
    import pytest
    with pytest.raises(ValueError):
        sieve.sieve(layout, keep=[(1, 0)], drop=[(2, 0)])


def test_merge():
    layout = load.from_gdstk_library(merge._build())
    merged = merge.merge(layout)
    assert len(merged.polys[(1, 0)]) == 1 and abs(merged.area_on((1, 0)) - 7.0) < 1e-9
    assert len(merge.merge(layout, layers=[(2, 0)]).polys[(1, 0)]) == 2


def test_write_roundtrip(tmp_path):
    layout = merge.merge(load.from_gdstk_library(merge._build()))
    path = str(tmp_path / "out.gds")
    write.write_gds(layout, path)
    back = load.from_gds(path)
    assert back.layers == layout.layers
    assert abs(back.area_on((1, 0)) - 7.0) < 1e-9 and abs(back.area_on((2, 0)) - 4.0) < 1e-9


def test_cli(tmp_path):
    src = str(tmp_path / "in.gds")
    merge._build().write_gds(src)
    out = str(tmp_path / "out.gds")
    res = cli.run(src, {"map": {"1/0": "3/0"}, "merge": True}, out)
    back = load.from_gds(out)
    assert back.layers == {(3, 0), (2, 0)}
    assert len(back.polys[(3, 0)]) == 1 and abs(back.area_on((3, 0)) - 7.0) < 1e-9


def test_cli_missing_file(tmp_path):
    import pytest
    with pytest.raises(SystemExit):
        cli.run(str(tmp_path / "nope.gds"), {}, str(tmp_path / "out.gds"))


def test_empty_layout(tmp_path):
    empty = load.Layout()
    assert remap.remap(empty, {(1, 0): (2, 0)}).polys == {}
    assert merge.merge(empty).polys == {}
    path = str(tmp_path / "e.gds")
    write.write_gds(empty, path)
    assert load.from_gds(path).layers == set()


def test_remap_no_match_and_noop_spec(tmp_path):
    import gdstk
    lib = gdstk.Library("x")
    c = lib.new_cell("c"); c.add(gdstk.rectangle((0, 0), (2, 2), layer=1))
    layout = load.from_gdstk_library(lib)
    assert remap.remap(layout, {(9, 0): (8, 0)}).layers == {(1, 0)}     # pass-through
    src = str(tmp_path / "in.gds"); lib.write_gds(src)
    out = str(tmp_path / "out.gds")
    assert cli.run(src, {}, out)["layers"] == [(1, 0)]                  # no-op spec round-trips
