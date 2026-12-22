"""Tests for derived borders and claimed tiles (DD-007)."""

import pytest

from saskan_grid.domain.models import (
    NONE,
    Boundary,
    Dataset,
    HexCoord,
    Layer,
    LayerRecord,
    Membership,
    NameRecord,
    Polity,
    PolityCatalog,
    PolityLevel,
)
from saskan_grid.domain.services import edge_tiles, hexes_in_extent, tile_edges
from saskan_grid.domain.services.borders import (
    Border,
    borders_on_day,
    claimed_on_day,
)
from saskan_grid.infrastructure.map_data import load_configured_dataset

LAND, REGION, PROVINCE = PolityLevel.LAND, PolityLevel.REGION, PolityLevel.PROVINCE
ZONE = PolityLevel.ZONE
KAHILAQOR = HexCoord(0, -1, 1)
KAHILABEQ = HexCoord(0, -2, 2)
KAHILAQOR_EAST = HexCoord(1, -1, 0)
TEST_FATUNIK = HexCoord(2, -2, 0)
KAHILAKOL = HexCoord(-1, 3, -2)
WEST_KOMIKOL = HexCoord(-2, 6, -4)
WEST_KOMIKOL_NORTH = HexCoord(-2, 5, -3)
EAST_KOMIKOL = HexCoord(-1, 6, -5)
EAST_KOMIKOL_EDGE = HexCoord(1, 5, -6)
KRUNKINOTTO = HexCoord(2, 4, -6)
MOUNTAIN = HexCoord(-5, -1, 6)
HILLS = HexCoord(-4, -1, 5)
SEA = HexCoord(5, -2, -3)
COAST = HexCoord(4, -2, -2)


@pytest.fixture(name="dataset", scope="module")
def dataset_fixture() -> Dataset:
    """The test bed."""
    return load_configured_dataset(dataset="testbed")


def border(
    dataset: Dataset, first: HexCoord, second: HexCoord, day: int
) -> Border | None:
    """The border between two neighbouring tiles on a day."""
    borders = borders_on_day(
        dataset, hexes_in_extent(dataset.spec, dataset.extent), day
    )
    for edge in tile_edges(first):
        if second in edge_tiles(edge):
            return borders.get(edge)
    raise AssertionError(f"{first} and {second} are not neighbours")


class TestTestbedBorders:
    """The DD-007 test-bed table."""

    @pytest.mark.parametrize(
        ("first", "second", "day_999", "day_1000"),
        [
            (KAHILAQOR, KAHILABEQ, Border(PROVINCE, False), Border(REGION, True)),
            (
                KAHILAQOR_EAST,
                TEST_FATUNIK,
                Border(REGION, True),
                Border(PROVINCE, False),
            ),
            (
                WEST_KOMIKOL_NORTH,
                HexCoord(-2, 4, -2),
                Border(LAND, False),
                Border(LAND, False),
            ),
            (
                WEST_KOMIKOL,
                EAST_KOMIKOL,
                Border(PROVINCE, False),
                Border(PROVINCE, False),
            ),
            (EAST_KOMIKOL_EDGE, KRUNKINOTTO, Border(LAND, True), Border(LAND, True)),
            (MOUNTAIN, HILLS, Border(LAND, False), Border(LAND, False)),
            (COAST, SEA, None, None),
            (KAHILAKOL, HexCoord(-1, 2, -1), None, None),
        ],
    )
    def test_table(
        self,
        dataset: Dataset,
        first: HexCoord,
        second: HexCoord,
        day_999: Border | None,
        day_1000: Border | None,
    ) -> None:
        """Level and softness of each kind of edge, before and after day 1000."""
        assert border(dataset, first, second, 999) == day_999
        assert border(dataset, first, second, 1000) == day_1000

    def test_unclaimed_tiles_share_no_border(self, dataset: Dataset) -> None:
        """Two "none" tiles have nothing different at any level."""
        assert border(dataset, MOUNTAIN, HexCoord(-6, 0, 6), 0) is None

    def test_only_drawn_tiles(self, dataset: Dataset) -> None:
        """Edges to tiles outside the given set get no border."""
        assert not borders_on_day(dataset, [KAHILAQOR], 0)
        pair = borders_on_day(dataset, [KAHILAQOR, KAHILABEQ], 0)
        assert list(pair.values()) == [Border(PROVINCE, False)]

    def test_claimed(self, dataset: Dataset) -> None:
        """Kahilaqor's 9 tiles are claimed from day 1000, in the order given."""
        tiles = hexes_in_extent(dataset.spec, dataset.extent)
        assert not claimed_on_day(dataset, tiles, 999)
        claimed = claimed_on_day(dataset, tiles, 1000)
        assert len(claimed) == 9
        assert KAHILAQOR in claimed
        assert list(claimed) == [tile for tile in tiles if tile in claimed]


class TestSyntheticBorders:
    """Cases the test bed does not have."""

    def test_no_layers(self, dataset: Dataset) -> None:
        """Without polity or claims layers there is nothing to draw."""
        empty = Dataset(dataset.spec, dataset.extent, {}, {}, polities=dataset.polities)
        assert not borders_on_day(empty, [KAHILAQOR, KAHILABEQ], 0)
        assert not claimed_on_day(empty, [KAHILAQOR], 0)

    def test_several_parents(self, dataset: Dataset) -> None:
        """Regions compare as sets: a second region on one side is a difference."""
        catalog = PolityCatalog(
            dict(dataset.polities.polities),
            dataset.polities.memberships
            + (
                Membership(
                    "province.kahilabeq",
                    "region.fatunik_dominion",
                ),
            ),
        )
        twin = Dataset(
            dataset.spec,
            dataset.extent,
            dict(dataset.sources),
            dict(dataset.layers),
            polities=catalog,
        )
        assert border(twin, KAHILAQOR, KAHILABEQ, 0) == Border(REGION, True)

    def test_loose_on_either_side(self, dataset: Dataset) -> None:
        """Softness comes from whichever side is loose."""
        polities = dataset.polities.polities
        assert polities["zone.krunkinotto"].boundary is Boundary.LOOSE
        assert polities["province.east_komikols"].boundary is Boundary.FIRM
        assert border(dataset, KRUNKINOTTO, EAST_KOMIKOL_EDGE, 0) == Border(LAND, True)


class TestZoneBorders:
    """DD-017 D2: land, then zone, then region, then province."""

    ROW = tuple(HexCoord(q, -q, 0) for q in range(5))
    VALUES = ("land.saskantinon", "zone.krunkinotto", "zone.firm", NONE, "land.komikol")

    @pytest.fixture(name="zones")
    def zones_fixture(self, dataset: Dataset) -> Dataset:
        """A row of tiles: land, loose zone, firm zone, unclaimed, land."""
        firm = Polity("zone.firm", ZONE, (NameRecord("zone.firm.name"),), Boundary.FIRM)
        catalog = PolityCatalog(
            dict(dataset.polities.polities) | {firm.id: firm},
            dataset.polities.memberships,
        )
        records = tuple(
            LayerRecord((tile,), value, "source.test")
            for tile, value in zip(self.ROW, self.VALUES)
        )
        layer = Layer(dataset.layers["polity"].definition, "L0", records)
        return Dataset(
            dataset.spec, dataset.extent, {}, {"polity": layer}, polities=catalog
        )

    @pytest.mark.parametrize(
        ("index", "expected"),
        [
            (0, Border(LAND, True)),  # a loose zone softens the land border
            (1, Border(ZONE, True)),
            (2, Border(ZONE, False)),
            (3, Border(LAND, False)),
        ],
    )
    def test_row(self, zones: Dataset, index: int, expected: Border) -> None:
        """The border between ROW[index] and ROW[index + 1]."""
        borders = borders_on_day(zones, self.ROW, 0)
        first, second = self.ROW[index], self.ROW[index + 1]
        found = [
            border
            for edge, border in borders.items()
            if set(edge_tiles(edge)) == {first, second}
        ]
        assert found == [expected]
