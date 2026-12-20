"""Tests for the water mask, tile fractions and merging (DD-012 D1–D5, D7)."""

import pytest
from PIL import Image, ImageDraw

from saskan_grid.domain.models import GridSpec, HexCoord, Layer, LayerRecord, Registry
from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.infrastructure.importers.land_water import (
    LAND,
    WATER,
    _water_share,
    merge,
    rounded,
    surface_for,
    tile_fractions,
    water_mask,
)
from saskan_grid.infrastructure.importers.settings import MaskSettings

from .conftest import COLOUR, LAND_RGB, MASK, SURFACE, TEXT_RGB, WATER_RGB, half_map

SPEC = GridSpec("L0", 40.0)
ALIGNMENT = ImageAlignment("map.png", 200, 100, 1.0, (100, 50))


def tile(q: int, r: int) -> HexCoord:
    """Return the tile at axial (q, r)."""
    return HexCoord(q, r, -q - r)


class TestWaterMask:
    """water_mask: colour test, then closing and opening (D1, D2)."""

    def test_half(self) -> None:
        """Water pixels become WATER, land pixels LAND."""
        mask = water_mask(half_map(), MASK)
        assert mask.mode == "L"
        assert mask.getpixel((20, 50)) == WATER
        assert mask.getpixel((180, 50)) == LAND

    def test_thin_line_dropped(self) -> None:
        """Water narrower than min_width_px is removed."""
        image = Image.new("RGB", (60, 60), LAND_RGB)
        ImageDraw.Draw(image).line([(0, 30), (59, 30)], fill=WATER_RGB, width=2)
        assert water_mask(image, MASK).getextrema() == (LAND, LAND)

    def test_text_filled(self) -> None:
        """A small light mark inside water stays water."""
        image = Image.new("RGB", (60, 60), WATER_RGB)
        image.paste(TEXT_RGB, (30, 30, 32, 32))
        assert water_mask(image, MASK).getextrema() == (WATER, WATER)

    def test_no_filters(self) -> None:
        """Filter sizes of 1 leave the colour test as it is."""
        image = Image.new("RGB", (60, 60), LAND_RGB)
        ImageDraw.Draw(image).line([(0, 30), (59, 30)], fill=WATER_RGB, width=2)
        mask = water_mask(image, MaskSettings(COLOUR, 1, 1))
        assert mask.getpixel((10, 30)) == WATER

    def test_bright_blue_is_land(self) -> None:
        """Blue brighter than value_max (a border line) is not water."""
        image = Image.new("RGB", (20, 20), (120, 170, 220))
        assert water_mask(image, MASK).getextrema() == (LAND, LAND)


class TestTileFractions:
    """tile_fractions over a map whose west half is water (D3)."""

    def test_values(self) -> None:
        """Tiles on the divide are half water; whole tiles 0 or 1."""
        mask = water_mask(half_map(), MASK)
        tiles = [tile(0, 0), tile(-2, 1), tile(2, -1)]
        fractions = tile_fractions(mask, ALIGNMENT, SPEC, tiles)
        assert fractions[tile(0, 0)] == pytest.approx(0.5, abs=0.03)
        assert fractions[tile(-2, 1)] == 1.0
        assert fractions[tile(2, -1)] == 0.0

    def test_edges(self) -> None:
        """Part-off tiles count their on-image part; off tiles are left out."""
        mask = water_mask(half_map(), MASK)
        fractions = tile_fractions(mask, ALIGNMENT, SPEC, [tile(-3, 1), tile(9, 0)])
        assert fractions == {tile(-3, 1): 1.0}

    def test_share_outside_polygon(self) -> None:
        """A box on the image that misses the polygon gives no share."""
        mask = Image.new("L", (10, 10), WATER)
        assert _water_share(mask, [(-10, -10), (5, -10), (-10, 5)]) is None


def test_rounded() -> None:
    """Fractions round to the step and stay within [0, 1]."""
    assert rounded(0.337, 0.05) == 0.35
    assert rounded(0.024, 0.05) == 0.0
    assert rounded(0.999, 0.05) == 1.0
    assert rounded(0.98, 0.3) == 0.9
    assert rounded(1.0, 0.3) == 0.9


@pytest.mark.parametrize(
    ("fraction", "surface"),
    [(0.0, "land"), (0.05, "land"), (0.1, "mixed"), (0.85, "mixed"), (0.9, "water")],
)
def test_surface_for(fraction: float, surface: str) -> None:
    """Land below land_below, water from water_from, mixed between (D5)."""
    assert surface_for(fraction, SURFACE) == surface


class TestMerge:
    """merge: replace own records, keep others, list conflicts (D7)."""

    def test_new(self) -> None:
        """With no layer, values group into sorted records."""
        merged = merge(
            None, {tile(1, 0): "land", tile(0, 0): "land", tile(0, 1): "water"}, "s.a"
        )
        assert merged.records == (
            LayerRecord((tile(0, 0), tile(1, 0)), "land", "s.a"),
            LayerRecord((tile(0, 1),), "water", "s.a"),
        )
        assert not merged.conflicts

    def test_numbers_sorted(self) -> None:
        """Numeric values sort by number."""
        merged = merge(None, {tile(0, 0): 0.5, tile(1, 0): 0.05}, "s.a")
        assert [record.value for record in merged.records] == [0.05, 0.5]

    def test_reimport(self, registry: Registry) -> None:
        """Own records are replaced; another source's tiles are conflicts."""
        layer = Layer(
            registry.layers["surface"],
            "L0",
            (
                LayerRecord((tile(0, 0),), "mixed", "s.hand"),
                LayerRecord((tile(1, 0), tile(2, 0)), "water", "s.a"),
            ),
        )
        merged = merge(layer, {tile(0, 0): "land", tile(1, 0): "land"}, "s.a")
        assert merged.records == (
            LayerRecord((tile(0, 0),), "mixed", "s.hand"),
            LayerRecord((tile(1, 0),), "land", "s.a"),
        )
        assert merged.conflicts == (tile(0, 0),)
