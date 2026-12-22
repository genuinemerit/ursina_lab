"""Tests for the left-button gestures, measuring and collecting (DD-015)."""

import pytest

from saskan_grid.domain.models import Glossary, GridSpec, HexCoord, WorldPoint
from saskan_grid.domain.services.layout import hex_to_world
from saskan_grid.infrastructure.map_data import ConfiguredMap, load_configured_map
from saskan_grid.presentation.collect import TileCollection, collected_note
from saskan_grid.presentation.measure import (
    DragTracker,
    Gesture,
    Measurement,
    measure_label,
)

L0 = GridSpec("L0", 40.0)
HERE = WorldPoint(0.0, 0.0)
A, B, C = HexCoord(0, 0, 0), HexCoord(1, 0, -1), HexCoord(2, 0, -2)


@pytest.fixture(name="world", scope="module")
def world_fixture() -> ConfiguredMap:
    """The test bed, for its glossary."""
    return load_configured_map(dataset="testbed")


class TestDragTracker:
    """Click, drag or Shift gesture (D1, D9)."""

    def test_click(self) -> None:
        """No movement, or movement within the threshold, is a click."""
        tracker = DragTracker(6.0).down((100.0, 100.0), HERE, shift=False)
        assert tracker.pressed and tracker.anchor == HERE
        tracker = tracker.moved((104.0, 103.0))
        ended, gesture = tracker.up()
        assert gesture is Gesture.SELECT
        assert not ended.pressed and ended.anchor is None

    def test_drag(self) -> None:
        """Past the threshold it measures, and stays a measurement."""
        tracker = DragTracker(6.0).down((0.0, 0.0), HERE, shift=False)
        tracker = tracker.moved((7.0, 0.0))
        assert tracker.gesture is Gesture.MEASURE
        tracker = tracker.moved((0.0, 0.0))
        assert tracker.up()[1] is Gesture.MEASURE

    def test_shift(self) -> None:
        """With Shift it collects however far the mouse moves."""
        tracker = DragTracker(6.0).down((0.0, 0.0), None, shift=True)
        tracker = tracker.moved((500.0, 0.0))
        assert tracker.up()[1] is Gesture.COLLECT

    def test_idle(self) -> None:
        """Moves and releases without a press change nothing."""
        tracker = DragTracker(6.0)
        assert tracker.moved((50.0, 50.0)) == tracker
        assert tracker.up() == (tracker, None)


class TestMeasurement:
    """Distance, tiles and label (D2, D3, D6)."""

    def test_distance_and_tiles(self) -> None:
        """km by Pythagoras; tiles by hex distance between the end tiles."""
        line = Measurement(WorldPoint(0.0, 0.0), WorldPoint(300.0, 400.0))
        assert line.distance_km == 500.0
        end = HexCoord.from_axial(9, -17)
        to_end = Measurement(HERE, hex_to_world(L0, end))
        assert to_end.tiles(L0, {A, end}) == 17

    def test_off_grid(self) -> None:
        """An end off the drawn tiles gives km only."""
        line = Measurement(WorldPoint(0.0, 0.0), WorldPoint(300.0, 400.0))
        assert line.tiles(L0, {A}) is None

    def test_label(self, world: ConfiguredMap) -> None:
        """Whole km from 10 km, one decimal below; tile or tiles."""
        glossary = world.glossary
        assert measure_label(glossary, 412.4, 10) == "412 km · 10 tiles"
        assert measure_label(glossary, 3.44, 1) == "3.4 km · 1 tile"
        assert measure_label(glossary, 9.96, None) == "10.0 km"
        assert measure_label(glossary, 10.0, None) == "10 km"
        assert measure_label(Glossary(), 5.0, None) == "ui.measure.km"


class TestCollection:
    """Toggle, paint, clear and the HUD note (D9, D12, D15)."""

    def test_click_toggles(self) -> None:
        """A Shift+click adds a tile; another removes it."""
        added = TileCollection().begin(A).end()
        assert added.tiles == {A} and added.adding is None
        assert not added.begin(A).end().tiles

    def test_paint_adds(self) -> None:
        """Starting on an empty tile, the drag adds everything it passes."""
        painted = TileCollection().begin(A).paint(B).paint(B).paint(None).paint(C)
        assert painted.tiles == {A, B, C}

    def test_paint_removes(self) -> None:
        """Starting on a collected tile, the drag removes."""
        full = TileCollection(frozenset({A, B, C}))
        assert full.begin(B).paint(C).paint(A).tiles == frozenset()

    def test_off_tiles_adds(self) -> None:
        """Starting off the tiles, the drag adds."""
        assert TileCollection().begin(None).paint(A).tiles == {A}

    def test_paint_needs_gesture(self) -> None:
        """Between gestures, painting does nothing."""
        assert TileCollection().paint(A) == TileCollection()

    def test_copied(self) -> None:
        """Copying marks the collection; any change unmarks it."""
        copied = TileCollection(frozenset({A})).marked_copied()
        assert copied.copied
        assert copied.begin(None).paint(A).copied  # A already in: no change
        assert not copied.begin(B).copied
        assert not copied.begin(A).copied  # removed
        assert copied.cleared() == TileCollection()

    def test_ordered(self) -> None:
        """Tiles come out by q, then r."""
        tiles = frozenset({C, HexCoord(0, 1, -1), A})
        assert TileCollection(tiles).ordered() == (A, HexCoord(0, 1, -1), C)

    def test_note(self, world: ConfiguredMap) -> None:
        """Count, then "copied"; nothing for an empty collection."""
        glossary = world.glossary
        two = TileCollection(frozenset({A, B}))
        assert collected_note(glossary, TileCollection()) == ""
        assert collected_note(glossary, two.begin(A).end()) == "1 collected"
        assert collected_note(glossary, two) == "2 collected"
        assert collected_note(glossary, two.marked_copied()) == "2 collected, copied"
