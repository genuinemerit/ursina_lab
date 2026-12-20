"""Tests for mouse-ray picking (DD-008 D1)."""

import pytest

from saskan_grid.domain.models import GridSpec, HexCoord, WorldPoint
from saskan_grid.domain.services import hex_to_world
from saskan_grid.presentation.picking import ground_hit, pick

SPEC = GridSpec("L0", 40.0)
TILES = frozenset({HexCoord(0, 0, 0), HexCoord(1, -1, 0), HexCoord(0, -1, 1)})


class TestGroundHit:
    """Where a ray meets the map plane."""

    def test_straight_down(self) -> None:
        """A ray straight down lands below its origin; scene z is world y."""
        assert ground_hit((3.0, 100.0, -7.0), (0.0, -1.0, 0.0)) == WorldPoint(3.0, -7.0)

    def test_angled(self) -> None:
        """An angled ray lands along its direction."""
        point = ground_hit((0.0, 10.0, 0.0), (1.0, -2.0, 0.5))
        assert point is not None
        assert point.x_km == pytest.approx(5.0)
        assert point.y_km == pytest.approx(2.5)

    def test_parallel(self) -> None:
        """A ray parallel to the map never meets it."""
        assert ground_hit((0.0, 10.0, 0.0), (1.0, 0.0, 0.0)) is None

    def test_away(self) -> None:
        """A ray pointing away from the map never meets it."""
        assert ground_hit((0.0, 10.0, 0.0), (0.0, 1.0, 0.0)) is None


class TestPick:
    """Which drawn tile is under a ray."""

    @pytest.mark.parametrize("tile", sorted(TILES, key=str))
    def test_centres(self, tile: HexCoord) -> None:
        """A ray down onto a tile's centre picks that tile."""
        centre = hex_to_world(SPEC, tile)
        origin = (centre.x_km, 500.0, centre.y_km)
        assert pick(SPEC, TILES, origin, (0.0, -1.0, 0.0)) == tile

    @pytest.mark.parametrize(
        ("y_km", "tile"), [(19.5, HexCoord(0, 0, 0)), (20.5, HexCoord(0, -1, 1))]
    )
    def test_either_side_of_edge(self, y_km: float, tile: HexCoord) -> None:
        """Points just either side of a shared edge pick the tile they are in."""
        assert pick(SPEC, TILES, (0.0, 50.0, y_km), (0.0, -1.0, 0.0)) == tile

    def test_off_tiles(self) -> None:
        """A ray onto an undrawn tile picks nothing."""
        assert pick(SPEC, TILES, (0.0, 50.0, -200.0), (0.0, -1.0, 0.0)) is None

    def test_miss(self) -> None:
        """A ray that never meets the map picks nothing."""
        assert pick(SPEC, TILES, (0.0, 50.0, 0.0), (0.0, 1.0, 0.0)) is None
