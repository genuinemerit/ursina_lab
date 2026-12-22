"""Tests for inspector panel content and shared labels, on the test bed."""

import pytest

from saskan_grid.domain.models import Glossary, HexCoord, Validity, WorldPoint
from saskan_grid.domain.services import hex_to_world
from saskan_grid.infrastructure.map_data import ConfiguredMap, load_configured_map
from saskan_grid.presentation.inspector_content import InspectorRow, InspectorWriter
from saskan_grid.presentation.labels import Labeler

KAHILAQOR = HexCoord(0, -1, 1)
MARSH = HexCoord(-2, 1, 1)
SEA = HexCoord(5, 0, -5)
UNCLAIMED = HexCoord(-5, 0, 5)
KRUNKINOTTO = HexCoord(2, 1, -3)
EAST_KOMIKOL = HexCoord(-1, 6, -5)
ALWAYS = "Test bed, always"
CORNER = WorldPoint(-987.6, 740.7)


@pytest.fixture(name="world", scope="module")
def world_fixture() -> ConfiguredMap:
    """The test bed, loaded once."""
    return load_configured_map(dataset="testbed")


def writer(world: ConfiguredMap, glossary: Glossary | None = None) -> InspectorWriter:
    """An inspector writer for the test bed."""
    return InspectorWriter(
        world.dataset,
        world.glossary if glossary is None else glossary,
        world.layer_order,
        CORNER,
    )


def rows(rows_: tuple[InspectorRow, ...]) -> dict[str, InspectorRow]:
    """Rows by label."""
    return {row.label: row for row in rows_}


class TestInspector:
    """What the panel says about single tiles."""

    def test_kahilaqor(self, world: ConfiguredMap) -> None:
        """The DD-008 example: tile [0, -1] on day 1000."""
        content = writer(world).content(KAHILAQOR, 1000)
        assert content.title == "Tile [0, -1]"
        assert content.position == "988 km E, 701 km S"
        assert [(row.label, row.value) for row in content.politics] == [
            ("Land", "Saskan Lands"),
            ("Region", "Fatunik Dominion"),
            ("Province", "Kahilaqor"),
        ]
        layers = rows(content.layers)
        assert [row.label for row in content.layers] == [
            world.glossary.text(f"layer.{name}.name") for name in world.layer_order
        ]
        assert layers["Elevation"] == InspectorRow("Elevation", "No data")
        assert layers["Landform"] == InspectorRow("Landform", "Valley", ALWAYS)
        assert layers["Polity"].value == "Kahilaqor"
        assert layers["Claims"] == InspectorRow(
            "Claims", "Kahila Lands", "Test bed, since day 1000"
        )
        assert layers["Districts"].note == ALWAYS

    def test_marsh_drains(self, world: ConfiguredMap) -> None:
        """The marsh's landform record changes on day 500."""
        before = rows(writer(world).content(MARSH, 499).layers)["Landform"]
        after = rows(writer(world).content(MARSH, 500).layers)["Landform"]
        assert before.note == "Test bed, until day 500"
        assert after.note == "Test bed, since day 500"
        assert before.value != after.value

    def test_position_from_origin(self, world: ConfiguredMap) -> None:
        """Positions count east and south from the origin; never "-0"."""
        point = hex_to_world(world.dataset.spec, MARSH)
        at_marsh = InspectorWriter(
            world.dataset, world.glossary, world.layer_order, point
        )
        assert at_marsh.content(MARSH, 0).position == "0 km E, 0 km S"
        assert writer(world).content(MARSH, 0).position == "918 km E, 741 km S"

    def test_sea(self, world: ConfiguredMap) -> None:
        """A sea tile has no polity record, so no politics."""
        content = writer(world).content(SEA, 0)
        assert {row.value for row in content.politics} == {"No data"}

    def test_unclaimed(self, world: ConfiguredMap) -> None:
        """A known unclaimed tile says so at every level."""
        content = writer(world).content(UNCLAIMED, 0)
        assert {row.value for row in content.politics} == {"Unclaimed"}
        assert rows(content.layers)["Polity"].value == "Unclaimed"

    def test_zone_only(self, world: ConfiguredMap) -> None:
        """A zone tile shows only its zone row (DD-017 D3)."""
        politics = writer(world).content(KRUNKINOTTO, 0).politics
        assert politics == (InspectorRow("Zone", "The Krunkinotto"),)

    def test_no_region(self, world: ConfiguredMap) -> None:
        """East Komikols belongs straight to its land: the region is empty."""
        politics = writer(world).content(EAST_KOMIKOL, 0).politics
        assert [row.value for row in politics] == [
            "Komikol Lands",
            "None",
            "East Komikols",
        ]

    def test_no_zone_row(self, world: ConfiguredMap) -> None:
        """Other tiles show land, region and province, and no zone row."""
        politics = writer(world).content(KAHILAQOR, 0).politics
        assert [row.label for row in politics] == ["Land", "Region", "Province"]

    def test_empty_glossary(self, world: ConfiguredMap) -> None:
        """With no glossary every text is its tag."""
        content = writer(world, Glossary()).content(KAHILAQOR, 1000)
        assert content.title == "ui.inspector.title"
        assert content.politics[0] == InspectorRow(
            "polity_level.land", "land.saskantinon.name"
        )

    @pytest.mark.parametrize(
        ("validity", "text"),
        [
            (Validity(), "always"),
            (Validity(valid_from=5), "since day 5"),
            (Validity(valid_to=9), "until day 9"),
            (Validity(5, 9), "days 5 to 9"),
        ],
    )
    def test_days(self, world: ConfiguredMap, validity: Validity, text: str) -> None:
        """Each kind of validity in words."""
        assert writer(world).days(validity) == text


class TestLabeler:
    """Value text shared by HUD and inspector."""

    def test_refs(self, world: ConfiguredMap) -> None:
        """Lists join by commas; an empty list is None; numbers carry units."""
        labeler = Labeler(world.dataset, world.glossary)
        layers = world.dataset.layers
        assert labeler.value_text(layers["claims"].definition, (), 0) == "None"
        assert labeler.value_text(layers["elevation_m"].definition, 200.0, 0) == (
            "200 m"
        )

    def test_unknown_catalog(self, world: ConfiguredMap) -> None:
        """An id in no known catalog shows as itself."""
        labeler = Labeler(world.dataset, world.glossary)
        assert labeler.entry_name(None, "thing.unknown", 0) == "thing.unknown"
