"""Tests for polity areas from a lands map (DD-018 D7)."""

import pytest
from PIL import Image

from saskan_grid.domain.models import (
    NONE,
    Boundary,
    GridSpec,
    HexCoord,
    ImageAlignment,
    Membership,
    NameRecord,
    Polity,
    PolityCatalog,
    PolityLevel,
)
from saskan_grid.infrastructure.importers.land_water import Outcome
from saskan_grid.infrastructure.importers.pixels import kept_pixels
from saskan_grid.infrastructure.importers.polities import (
    MAX_SEEDS,
    Canvas,
    TilePolity,
    barriers,
    fill,
    from_neighbours,
    line_mask,
    polity_judge,
    tile_polities,
)
from saskan_grid.infrastructure.importers.settings import LineSettings, Seed

from .conftest import LAND_RGB

LINE_RGB = (60, 55, 40)
LINES = LineSettings(darker_by=30, value_max=120, close_px=1, edge_px=0)
SPEC = GridSpec("L0", 40.0)
ALIGNMENT = ImageAlignment("map.png", 200, 100, 1.0, (100, 50))
CANVAS = Canvas(ALIGNMENT, SPEC, 1.0)
WEST, EAST = Seed("land.west", ((50, 50),)), Seed("land.east", ((150, 50),))


def wall(width: int = 200, height: int = 100, at: int = 100) -> Image.Image:
    """A barrier image with one vertical wall, 2 px wide, at column ``at``."""
    image = Image.new("L", (width, height), 0)
    image.paste(255, (at - 1, 0, at + 1, height))
    return image


class TestLineMask:
    """Step 1: lines are darker than the underlay, and dark."""

    def test_line_found(self) -> None:
        """A dark line on the lands map is found; equal pixels are not."""
        underlay = Image.new("RGB", (20, 10), LAND_RGB)
        lands = underlay.copy()
        lands.paste(LINE_RGB, (9, 0, 11, 10))
        mask = line_mask(lands, underlay, LINES)
        assert mask.getpixel((10, 5)) == 255
        assert mask.getpixel((2, 5)) == 0

    def test_dark_ground_is_not_a_line(self) -> None:
        """Dark on both maps is ground, not a line; thickening widens lines."""
        underlay = Image.new("RGB", (20, 10), LINE_RGB)
        assert line_mask(underlay, underlay, LINES).getbbox() is None
        lands = Image.new("RGB", (20, 10), LAND_RGB)
        lands.paste(LINE_RGB, (10, 0, 11, 10))
        thick = LineSettings(30, 120, 3, 0)
        base = Image.new("RGB", (20, 10), LAND_RGB)
        assert line_mask(lands, base, thick).getpixel((11, 5)) == 255


class TestBarriers:
    """Step 2: lines, water, ignore boxes and the edge frame."""

    def test_parts(self) -> None:
        """Any line pixel, mostly-water pixels, ignored pixels, the frame."""
        lines = Image.new("L", (20, 20), 0)
        lines.putpixel((4, 4), 255)
        water = Image.new("L", (20, 20), 0)
        water.paste(255, (10, 0, 20, 20))
        boxed = ImageAlignment("m", 20, 20, 1.0, (10, 10), ((0, 16, 4, 20),))
        keep = kept_pixels(boxed, (10, 10), 0.5)
        result = barriers(lines, water, keep, (10, 10), edge_px=1)
        assert result.getpixel((2, 2)) == 255  # the line, at half size
        assert result.getpixel((7, 5)) == 255  # water
        assert result.getpixel((1, 8)) == 255  # ignored
        assert result.getpixel((0, 5)) == 255  # the frame
        assert result.getpixel((3, 5)) == 0

    def test_no_frame_no_keep(self) -> None:
        """Without a frame or boxes the edge stays open."""
        empty = Image.new("L", (10, 10), 0)
        assert barriers(empty, empty, None, (10, 10)).getbbox() is None


class TestFill:
    """Step 3: seed points flood-fill, seed boxes take what is left."""

    def test_two_areas(self) -> None:
        """A wall parts two seeds' areas; nothing is left unreached."""
        filled = fill(wall(), (WEST, EAST), 1.0)
        assert filled.labels.getpixel((10, 10)) == 1
        assert filled.labels.getpixel((190, 90)) == 2
        assert filled.labels.getpixel((100, 50)) == 0
        assert filled.unreached.getbbox() is None

    def test_scale_and_box(self) -> None:
        """Points are scaled; a box takes only land no fill reached."""
        filled = fill(
            wall(100, 50, 50),
            (Seed("land.west", ((50, 50),)), Seed("zone.box", (), ((0, 0, 200, 100),))),
            0.5,
        )
        assert filled.labels.getpixel((10, 10)) == 1
        assert filled.labels.getpixel((90, 40)) == 2

    def test_unreached(self) -> None:
        """Land with no seed is reported."""
        filled = fill(wall(), (WEST,), 1.0)
        assert filled.unreached.getpixel((150, 50)) == 255
        assert filled.unreached.getpixel((50, 50)) == 0

    def test_same_seed_twice(self) -> None:
        """A second point in the seed's own area is fine."""
        seed = Seed("land.west", ((50, 50), (60, 60)))
        assert fill(wall(), (seed,), 1.0).labels.getpixel((10, 10)) == 1

    @pytest.mark.parametrize(
        ("seeds", "message"),
        [
            ((Seed("land.a", ((500, 5),)),), r"land.a at \[500, 5\] is off the image"),
            ((Seed("land.a", ((100, 5),)),), "lies on a border line"),
            (
                (Seed("land.a", ((50, 5),)), Seed("land.b", ((60, 5),))),
                "already filled for land.a: a border line has a gap",
            ),
            (
                (Seed("land.a", (), ((0, 0, 300, 10),)),),
                r"land.a box \[0, 0, 300, 10\] is not inside the image",
            ),
            (tuple(Seed("land.a", (), ((0, 0, 1, 1),)) for _ in range(255)), "at most"),
        ],
    )
    def test_errors(self, seeds: tuple[Seed, ...], message: str) -> None:
        """Badly placed seeds are refused with their polity and position."""
        assert MAX_SEEDS == 254
        with pytest.raises(ValueError, match=message):
            fill(wall(), seeds, 1.0)


class TestTilePolities:
    """Step 4: the majority polity per tile."""

    def test_majority(self) -> None:
        """Tiles take the polity with most pixels; the middle one is split."""
        filled = fill(wall(), (WEST, EAST), 1.0)
        tiles = [HexCoord(-2, 1, 1), HexCoord(0, 0, 0), HexCoord(2, -1, -1)]
        result = tile_polities(
            filled,
            ["land.west", "land.east"],
            CANVAS,
            tiles,
            0.05,
        )
        assert result.assigned[tiles[0]] == TilePolity("land.west", 1.0)
        assert result.assigned[tiles[2]].polity == "land.east"
        assert 0.4 < result.assigned[tiles[1]].purity < 0.6
        assert not result.unreached

    def test_open_sea_and_off_image(self) -> None:
        """No land, no record; off the image, nothing at all."""
        sea = Image.new("L", (200, 100), 255)
        filled = fill(sea, (), 1.0)
        tiles = [HexCoord(0, 0, 0), HexCoord(20, 0, -20)]
        result = tile_polities(filled, [], CANVAS, tiles, 0.05)
        assert not result.assigned
        assert not result.unreached

    def test_unreached_tile(self) -> None:
        """Land no seed reached is reported when neighbours do not agree."""
        filled = fill(wall(), (WEST,), 1.0)
        east = HexCoord(2, -1, -1)
        result = tile_polities(filled, ["land.west"], CANVAS, [east], 0.05)
        assert result.unreached == (east,)

    def test_same_polity_seeds_add_up(self) -> None:
        """Two seeds of one polity count together."""
        seeds = (Seed("land.a", ((50, 50),)), Seed("land.a", ((150, 50),)))
        filled = fill(wall(), seeds, 1.0)
        origin = HexCoord(0, 0, 0)
        result = tile_polities(filled, ["land.a", "land.a"], CANVAS, [origin], 0.05)
        assert result.assigned[origin] == TilePolity("land.a", 1.0)


class TestFromNeighbours:
    """Unreached tiles take their neighbours' polity when all agree."""

    def test_row_fills(self) -> None:
        """A row of two label tiles fills; ambiguous tiles stay unreached."""
        a, b = TilePolity("land.a", 0.9), TilePolity("land.b", 0.9)
        middle, next_to = HexCoord(0, 0, 0), HexCoord(1, 0, -1)
        assigned = {
            HexCoord(0, -1, 1): a,
            HexCoord(-1, 0, 1): a,
            HexCoord(-1, 1, 0): a,
            HexCoord(0, 1, -1): a,
            HexCoord(1, -1, 0): a,
            HexCoord(2, -1, -1): a,
            HexCoord(2, 0, -2): a,
            HexCoord(1, 1, -2): a,
        }
        result = from_neighbours(assigned, [middle, next_to])
        assert result.assigned[middle] == TilePolity("land.a", 1.0)
        assert set(result.from_neighbours) == {middle, next_to}
        mixed = dict(assigned) | {HexCoord(0, 1, -1): b}
        assert from_neighbours(mixed, [middle]).unreached == (middle,)

    def test_too_few_neighbours(self) -> None:
        """Fewer than three assigned neighbours is not enough."""
        a = TilePolity("land.a", 0.9)
        lone = HexCoord(0, 0, 0)
        result = from_neighbours({HexCoord(0, -1, 1): a, HexCoord(1, -1, 0): a}, [lone])
        assert result.unreached == (lone,)


def polity(polity_id: str) -> Polity:
    """A firm polity whose level comes from its id."""
    level = PolityLevel(polity_id.split(".")[0])
    return Polity(polity_id, level, (NameRecord(f"{polity_id}.name"),), Boundary.FIRM)


@pytest.mark.parametrize(
    ("held", "imported", "outcome"),
    [
        ("land.west", "land.west", Outcome.SAME),
        ("land.west", "region.west_part", Outcome.BROADER),
        ("region.west_part", "land.west", Outcome.NARROWER),
        ("land.east", "region.west_part", Outcome.CONFLICT),
        (NONE, "region.west_part", Outcome.CONFLICT),
        ("land.west", "land.gone", Outcome.CONFLICT),
        (1.5, "land.west", Outcome.CONFLICT),
    ],
)
def test_polity_judge(held: object, imported: str, outcome: Outcome) -> None:
    """Within each other or not, by the catalog's memberships (DD-019 D2)."""
    catalog = PolityCatalog(
        {key: polity(key) for key in ("land.west", "land.east", "region.west_part")},
        (Membership("region.west_part", "land.west"),),
    )
    assert polity_judge(catalog)(held, imported) is outcome  # type: ignore[arg-type]
