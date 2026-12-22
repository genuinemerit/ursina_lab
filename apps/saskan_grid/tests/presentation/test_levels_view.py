"""Tests for moving between grid levels in the view (DD-014 D5–D8)."""

import pytest

from saskan_grid.domain.models import Glossary, GridSpec, HexCoord, WorldPoint
from saskan_grid.domain.services.layout import hex_to_world
from saskan_grid.domain.services.levels import patch
from saskan_grid.infrastructure.config import load_display_settings
from saskan_grid.infrastructure.map_data import ConfiguredMap, load_configured_map
from saskan_grid.presentation.camera_state import CameraState
from saskan_grid.presentation.coloring import Colorer
from saskan_grid.presentation.frame import context_colors
from saskan_grid.presentation.hud_content import HudWriter, level_note
from saskan_grid.presentation.level_state import LevelState, patch_view
from saskan_grid.presentation.style import LayerStyle

L0 = GridSpec("L0", 40.0)
L1 = GridSpec("L1", 2.0)
TILE = HexCoord(0, -1, 1)
CAMERA = CameraState(WorldPoint(10.0, 20.0), 900.0, heading_deg=30.0)


@pytest.fixture(name="world", scope="module")
def world_fixture() -> ConfiguredMap:
    """The test bed, loaded once."""
    return load_configured_map(dataset="testbed")


class TestLevelState:
    """Descend and ascend (D5, D7)."""

    def test_round_trip(self) -> None:
        """Descending remembers the tile and camera; ascending gives them back."""
        top = LevelState()
        assert not top.in_patch
        down = top.descend(TILE, CAMERA)
        assert down is not None and down.in_patch
        assert down.parent == TILE
        back = down.ascend()
        assert back == (LevelState(), TILE, CAMERA)

    def test_nothing_happens(self) -> None:
        """No selection, a second descend, or ascending from the top: None."""
        assert LevelState().descend(None, CAMERA) is None
        assert LevelState().ascend() is None
        down = LevelState(TILE, CAMERA)
        assert down.descend(HexCoord(1, 0, -1), CAMERA) is None

    def test_parent_and_camera_together(self) -> None:
        """A patch state needs both."""
        with pytest.raises(ValueError, match="both"):
            LevelState(TILE, None)
        with pytest.raises(ValueError, match="both"):
            LevelState(None, CAMERA)


def test_patch_view(world: ConfiguredMap) -> None:
    """The camera frames view_widths parent tiles, straight down, and stays near."""
    settings = load_display_settings(world.registry, world.dataset.layers)
    start, limits = patch_view(L0, TILE, settings.levels, settings.camera, (90.0, 1.5))
    centre = hex_to_world(L0, TILE)
    assert start.target.x_km == pytest.approx(centre.x_km)
    assert start.target.y_km == pytest.approx(centre.y_km)
    assert (start.heading_deg, start.tilt_deg) == (0.0, 0.0)
    # 3 tiles of 40 km across a 90° lens: half of 120 km over tan 45°.
    assert start.distance_km == pytest.approx(60.0 * 1.5)
    assert limits.min_distance_km == settings.levels.min_distance_km
    assert limits.max_distance_km == pytest.approx(
        start.distance_km * settings.camera.max_distance
    )
    assert limits.area.max_x_km - limits.area.min_x_km == pytest.approx(120.0)
    assert limits.area.contains(centre)


class TestHud:
    """The level in the HUD subtitle (D8)."""

    def test_level_note(self, world: ConfiguredMap) -> None:
        """Whole map, or a patch with its parent tile."""
        assert level_note(world.glossary, L0, None) == "L0 (40 km)"
        assert level_note(world.glossary, L1, TILE) == "L1 (2 km) in [0, -1]"
        assert level_note(Glossary(), L1, TILE) == "ui.hud.level_within"

    def test_subtitle(self, world: ConfiguredMap) -> None:
        """The note ends the subtitle of a patch's HUD."""
        dataset = patch(world.dataset, TILE, L1)
        layer = dataset.layers["landform"]
        colorer = Colorer(layer.definition, {}, LayerStyle())
        note = level_note(world.glossary, L1, TILE)
        hud = HudWriter(dataset, world.glossary, 12, note).content(colorer, 0, None)
        assert hud.subtitle == "Geographic  ·  Day 0  ·  L1 (2 km) in [0, -1]"


def test_context_colors() -> None:
    """Context tiles fade; the parent tile turns fully transparent (D6)."""
    tiles = (HexCoord(0, 0, 0), TILE, HexCoord(1, 0, -1))
    colors = ((1.0, 0.0, 0.0, 1.0), (0.0, 1.0, 0.0, 1.0), (0.0, 0.0, 1.0, 0.5))
    assert context_colors(colors, tiles, TILE, 0.4) == (
        (1.0, 0.0, 0.0, 0.4),
        (0.0, 1.0, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.2),
    )
