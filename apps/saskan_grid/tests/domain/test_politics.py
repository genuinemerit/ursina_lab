"""Tests for the political queries: names, parents, polity_at, districts_at."""

import pytest

from saskan_grid.domain.models import (
    NONE,
    Aggregate,
    Boundary,
    Category,
    Dataset,
    District,
    Extent,
    GridSpec,
    HexCoord,
    Layer,
    LayerDef,
    LayerRecord,
    Membership,
    NameRecord,
    Polity,
    PolityCatalog,
    PolityLevel,
    Validity,
    ValueKind,
)
from saskan_grid.domain.services import (
    districts_at,
    name_on_day,
    parents_on_day,
    polity_at,
    value_on_day,
    within,
)

SPEC = GridSpec("L0", 40.0)
EXTENT = Extent(-100.0, -100.0, 100.0, 100.0)
SRC = "source.test"
QOR = HexCoord(0, 0, 0)
KOMIKOL = HexCoord(1, 0, -1)
WILD = HexCoord(0, 1, -1)
DESERT = HexCoord(-1, 1, 0)
SEA = HexCoord(1, -1, 0)
LAND, REGION, PROVINCE = PolityLevel.LAND, PolityLevel.REGION, PolityLevel.PROVINCE
ZONE = PolityLevel.ZONE
WILDS = HexCoord(2, -1, -1)


def polity(polity_id: str) -> Polity:
    """A firm polity whose level comes from its id."""
    level = PolityLevel(polity_id.split(".")[0])
    return Polity(polity_id, level, (NameRecord(f"{polity_id}.name"),), Boundary.FIRM)


CATALOG = PolityCatalog(
    {
        key: polity(key)
        for key in (
            "land.saskantinon",
            "land.komikol",
            "land.wesshewen",
            "zone.krunkinotto",
            "region.kahila_lands",
            "region.fatunik_dominion",
            "province.kahilaqor",
            "province.east_komikols",
        )
    },
    (
        Membership(
            "province.kahilaqor", "region.kahila_lands", Validity(valid_to=1000)
        ),
        Membership(
            "province.kahilaqor", "region.fatunik_dominion", Validity(valid_from=1000)
        ),
        Membership("region.kahila_lands", "land.saskantinon"),
        Membership("region.fatunik_dominion", "land.saskantinon"),
        Membership("province.east_komikols", "land.komikol"),
    ),
)
POLITY_DEF = LayerDef(
    "polity", Category.POLITICAL, ValueKind.REF, Aggregate.MODE, catalog="polities"
)
DISTRICTS_DEF = LayerDef(
    "districts",
    Category.CULTURAL,
    ValueKind.REFS,
    Aggregate.UNION,
    catalog="districts",
)
DISTRICT = District(
    "district.test",
    (
        NameRecord("district.test.name", Validity(valid_to=500)),
        NameRecord("district.test.later_name", Validity(500, 600)),
    ),
    "district_kind.cultural",
    official=False,
    boundary=Boundary.LOOSE,
)


def dataset(with_layers: bool = True) -> Dataset:
    """A small dataset covering each case of polity_at."""
    layers = {}
    if with_layers:
        layers = {
            "polity": Layer(
                POLITY_DEF,
                "L0",
                (
                    LayerRecord((QOR,), "province.kahilaqor", SRC),
                    LayerRecord((KOMIKOL,), "province.east_komikols", SRC),
                    LayerRecord((WILD,), NONE, SRC),
                    LayerRecord((DESERT,), "land.wesshewen", SRC),
                    LayerRecord((WILDS,), "zone.krunkinotto", SRC),
                ),
            ),
            "districts": Layer(
                DISTRICTS_DEF,
                "L0",
                (LayerRecord((QOR,), ("district.test",), SRC, Validity(valid_to=600)),),
            ),
        }
    return Dataset(
        SPEC,
        EXTENT,
        {},
        layers,
        polities=CATALOG,
        districts={"district.test": DISTRICT},
    )


class TestNamesAndParents:
    """name_on_day and parents_on_day."""

    def test_name_on_day(self) -> None:
        """The name in force on the day, or None."""
        assert name_on_day(DISTRICT, 499) == "district.test.name"
        assert name_on_day(DISTRICT, 500) == "district.test.later_name"
        assert name_on_day(DISTRICT, 600) is None

    def test_parents_on_day(self) -> None:
        """Membership links that hold on the day."""
        assert parents_on_day(CATALOG, "province.kahilaqor", 999) == (
            "region.kahila_lands",
        )
        assert parents_on_day(CATALOG, "province.kahilaqor", 1000) == (
            "region.fatunik_dominion",
        )
        assert not parents_on_day(CATALOG, "land.komikol", 0)

    def test_within(self) -> None:
        """Membership chains upward, ignoring dates; never within itself."""
        assert within(CATALOG, "province.kahilaqor", "land.saskantinon")
        assert within(CATALOG, "province.kahilaqor", "region.kahila_lands")
        assert within(CATALOG, "province.kahilaqor", "region.fatunik_dominion")
        assert not within(CATALOG, "land.saskantinon", "province.kahilaqor")
        assert not within(CATALOG, "province.east_komikols", "land.saskantinon")
        assert not within(CATALOG, "land.komikol", "land.komikol")

    def test_value_on_day(self) -> None:
        """A tile's layer value on the day, or None."""
        layer = dataset().layers["districts"]
        assert value_on_day(layer, QOR, 0) == ("district.test",)
        assert value_on_day(layer, QOR, 600) is None
        assert value_on_day(layer, SEA, 0) is None


class TestPolityAt:
    """polity_at follows memberships upward."""

    @pytest.mark.parametrize(
        ("tile", "day", "expected"),
        [
            (
                QOR,
                999,
                ("land.saskantinon", "region.kahila_lands", "province.kahilaqor"),
            ),
            (
                QOR,
                1000,
                ("land.saskantinon", "region.fatunik_dominion", "province.kahilaqor"),
            ),
            (KOMIKOL, 0, ("land.komikol", None, "province.east_komikols")),
            (DESERT, 0, ("land.wesshewen", None, None)),
            (WILD, 0, (None, None, None)),
        ],
    )
    def test_levels(
        self, tile: HexCoord, day: int, expected: tuple[str | None, ...]
    ) -> None:
        """Land, region and province for each kind of tile; None means ()."""
        for level, want in zip((LAND, REGION, PROVINCE), expected):
            result = polity_at(dataset(), tile, level, day)
            assert result == (() if want is None else (want,))

    @pytest.mark.parametrize(
        ("tile", "zone"),
        [(WILDS, ("zone.krunkinotto",)), (QOR, ()), (DESERT, ()), (WILD, ())],
    )
    def test_zone(self, tile: HexCoord, zone: tuple[str, ...]) -> None:
        """A zone tile is in its zone and nothing else; no lookup reaches a zone."""
        assert polity_at(dataset(), tile, ZONE, 0) == zone
        if zone:
            for level in (LAND, REGION, PROVINCE):
                assert not polity_at(dataset(), tile, level, 0)

    def test_unauthored(self) -> None:
        """A tile without a polity record gives None at every level."""
        for level in PolityLevel:
            assert polity_at(dataset(), SEA, level, 0) is None

    def test_no_layer(self) -> None:
        """A dataset without a polity layer gives None."""
        assert polity_at(dataset(with_layers=False), QOR, LAND, 0) is None

    def test_several_parents(self) -> None:
        """A province in two regions at once reaches both, sorted, and the
        shared land once."""
        catalog = PolityCatalog(
            dict(CATALOG.polities),
            CATALOG.memberships
            + (
                Membership(
                    "province.kahilaqor", "region.fatunik_dominion", Validity(0, 1)
                ),
            ),
        )
        data = Dataset(SPEC, EXTENT, {}, dict(dataset().layers), polities=catalog)
        assert polity_at(data, QOR, REGION, 0) == (
            "region.fatunik_dominion",
            "region.kahila_lands",
        )
        assert polity_at(data, QOR, LAND, 0) == ("land.saskantinon",)


class TestDistrictsAt:
    """districts_at reads the districts layer."""

    def test_in_district(self) -> None:
        """A tile with a record."""
        assert districts_at(dataset(), QOR, 0) == ("district.test",)

    def test_not_in_district(self) -> None:
        """No record, an expired record, or no layer give ()."""
        assert not districts_at(dataset(), SEA, 0)
        assert not districts_at(dataset(), QOR, 600)
        assert not districts_at(dataset(with_layers=False), QOR, 0)
