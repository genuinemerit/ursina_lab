"""Tests for HUD text and frames, on the test bed."""

import pytest

from saskan_grid.domain.models import Glossary, HexCoord
from saskan_grid.domain.services import hexes_in_extent
from saskan_grid.domain.services.borders import borders_on_day
from saskan_grid.infrastructure.config import load_display_settings
from saskan_grid.infrastructure.map_data import ConfiguredMap, load_configured_map
from saskan_grid.presentation.coloring import Colorer
from saskan_grid.presentation.frame import FrameBuilder
from saskan_grid.presentation.hud_content import HudLine, HudWriter
from saskan_grid.presentation.inspector_content import InspectorWriter
from saskan_grid.presentation.style import LayerStyle
from saskan_grid.presentation.view_state import ViewState

MARSH = HexCoord(-2, 1, 1)
SEA = HexCoord(5, 0, -5)


@pytest.fixture(name="world", scope="module")
def world_fixture() -> ConfiguredMap:
    """The test bed, loaded once."""
    return load_configured_map(dataset="testbed")


def builder(world: ConfiguredMap, legend_max: int = 12) -> FrameBuilder:
    """A frame builder over all test-bed tiles."""
    dataset = world.dataset
    tiles = tuple(hexes_in_extent(dataset.spec, dataset.extent))
    settings = load_display_settings(world.registry, dataset.layers)
    return FrameBuilder(
        HudWriter(dataset, world.glossary, legend_max),
        tiles,
        settings,
        InspectorWriter(
            dataset, world.glossary, world.layer_order, settings.inspector.origin
        ),
    )


def state(world: ConfiguredMap, layer: str, day: int) -> ViewState:
    """The view of one layer on one day."""
    return ViewState.start(world.layer_order, layer, day, 100)


class TestFrames:
    """Colours and HUD for whole layers."""

    def test_landform(self, world: ConfiguredMap) -> None:
        """English title, category and day; every value in the legend."""
        frames = builder(world)
        frame = frames.build(state(world, "landform", 0))
        assert len(frame.colors) == 144
        assert frame.hud.title == "Landform"
        assert frame.hud.subtitle == "Geographic  ·  Day 0"
        texts = [line.text for line in frame.hud.legend]
        assert texts[:3] == ["Plains", "Hills", "Mountains"]
        assert texts[-1] == "No data"

    def test_tile_opacity(self, world: ConfiguredMap) -> None:
        """Faded tiles keep their colour, lose alpha; the HUD says so."""
        frames = builder(world)
        base = state(world, "landform", 0)
        full = frames.build(base)
        faded = frames.build(base.with_tile_opacities([0.6]))
        assert faded.colors[0][:3] == full.colors[0][:3]
        assert faded.colors[0][3] == pytest.approx(full.colors[0][3] * 0.6)
        assert faded.hud.subtitle == "Geographic  ·  Day 0  ·  Tiles 60%"
        assert faded.hud.legend == full.hud.legend

    def test_note(self, world: ConfiguredMap) -> None:
        """A note, such as the collected count, ends the subtitle."""
        frame = builder(world).build(state(world, "landform", 0), "2 collected")
        assert frame.hud.subtitle == "Geographic  ·  Day 0  ·  2 collected"

    def test_marsh_drains(self, world: ConfiguredMap) -> None:
        """The marsh's colour changes between day 499 and day 500."""
        frames = builder(world)
        index = frames.tiles.index(MARSH)
        before = frames.build(state(world, "landform", 400)).colors[index]
        after = frames.build(state(world, "landform", 500)).colors[index]
        assert before != after

    def test_sea_is_no_data(self, world: ConfiguredMap) -> None:
        """Sea tiles have no polity: the no-data colour."""
        frames = builder(world)
        frame = frames.build(state(world, "polity", 0))
        index = frames.tiles.index(SEA)
        assert frame.colors[index] == frames.settings.palette.no_data

    def test_polity_names_by_day(self, world: ConfiguredMap) -> None:
        """Legend: Unclaimed first, then names on the day, sorted."""
        frames = builder(world)
        early = [
            line.text for line in frames.build(state(world, "polity", 0)).hud.legend
        ]
        late = [
            line.text for line in frames.build(state(world, "polity", 1000)).hud.legend
        ]
        assert early[0] == "Unclaimed"
        assert "Fatunik province (test)" in early
        assert "Fatunik province, renamed (test)" in late
        names = early[1:-1]
        assert names == sorted(names, key=str.casefold)

    def test_claims_from_day_1000(self, world: ConfiguredMap) -> None:
        """No claims before day 1000; the Kahila Lands claim after."""
        frames = builder(world)
        before = frames.build(state(world, "claims", 999)).hud.legend
        after = frames.build(state(world, "claims", 1000)).hud.legend
        assert [line.text for line in before] == ["No data"]
        assert [line.text for line in after] == ["Kahila Lands", "No data"]

    def test_legend_max(self, world: ConfiguredMap) -> None:
        """Ref legends stop at legend_max, then "+N more"."""
        legend = (
            builder(world, legend_max=3).build(state(world, "polity", 0)).hud.legend
        )
        assert len(legend) == 5
        assert legend[3] == HudLine("+5 more")

    def test_num_legend(self, world: ConfiguredMap) -> None:
        """Num legends show the range ends with the unit."""
        legend = builder(world).build(state(world, "elevation_m", 0)).hud.legend
        assert [line.text for line in legend[:2]] == ["-500 m", "9000 m"]


class TestHudWriter:
    """Labels without a glossary entry, or without a catalog entry."""

    def test_missing_glossary(self, world: ConfiguredMap) -> None:
        """With an empty glossary, labels are the tags themselves."""
        writer = HudWriter(world.dataset, Glossary(), 12)
        layer = world.dataset.layers["districts"]
        values = {HexCoord(0, -3, 3): ("district.test_cultural",)}
        hud = writer.content(Colorer(layer.definition, values, LayerStyle()), 0, None)
        assert hud.title == "layer.districts.name"
        assert hud.subtitle == "category.cultural  ·  ui.hud.day"
        assert [line.text for line in hud.legend] == ["district.test_cultural.name"]

    def test_unknown_id(self, world: ConfiguredMap) -> None:
        """An id missing from the catalog shows as itself."""
        writer = HudWriter(world.dataset, world.glossary, 12)
        definition = world.registry.layers["polity"]
        hud = writer.content(
            Colorer(definition, {HexCoord(0, 0, 0): "province.nowhere"}, LayerStyle()),
            0,
            None,
        )
        assert hud.legend == (HudLine("province.nowhere", hud.legend[0].color),)

    def test_no_catalog(self, world: ConfiguredMap) -> None:
        """A ref layer whose catalog the dataset lacks still labels by id."""
        writer = HudWriter(world.dataset, world.glossary, 12)
        definition = world.registry.layers["polity"]
        other = type(definition)(
            "places",
            definition.category,
            definition.kind,
            definition.aggregate,
            catalog="places",
        )
        hud = writer.content(
            Colorer(other, {HexCoord(0, 0, 0): "place.a"}, LayerStyle()), 0, None
        )
        assert hud.legend[0].text == "place.a"


class TestOverlay:
    """Border overlay groups for a day."""

    def test_day_999(self, world: ConfiguredMap) -> None:
        """No hatching; province, region and land groups in draw order."""
        groups = builder(world).overlay(999)
        names = [group.name for group in groups]
        assert names == [
            "province",
            "region_loose",
            "land_loose",
            "land",
        ]

    def test_day_1000(self, world: ConfiguredMap) -> None:
        """Hatching first once Kahilaqor is claimed."""
        groups = builder(world).overlay(1000)
        assert groups[0].name == "claims"
        assert groups[0].mesh.indices

    def test_styles_applied(self, world: ConfiguredMap) -> None:
        """Colours, loose opacity, thickness and dashes come from settings."""
        frames = builder(world)
        borders = frames.settings.borders
        by_name = {group.name: group for group in frames.overlay(999)}
        assert by_name["land"].color == borders.land.color
        assert by_name["land"].thickness == borders.land.thickness
        loose = by_name["land_loose"].color
        assert loose[3] == pytest.approx(borders.land.color[3] * borders.loose_alpha)
        # Province edges are 23.09 km: dashes 6 km, gaps 4 km give 3 per edge.
        edges = borders_on_day(world.dataset, frames.tiles, 999)
        province_edges = sum(1 for b in edges.values() if b.level == "province")
        assert len(by_name["province"].mesh.indices) == 3 * province_edges
        region_edges = sum(1 for b in edges.values() if b.level == "region")
        assert len(by_name["region_loose"].mesh.indices) == region_edges

    def test_stable(self, world: ConfiguredMap) -> None:
        """The same day gives the same meshes."""
        assert builder(world).overlay(1000) == builder(world).overlay(1000)
