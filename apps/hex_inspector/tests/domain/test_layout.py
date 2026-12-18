"""Tests for hex <-> km layout (ADR-006 §1)."""

import math

from hypothesis import given
from hypothesis import strategies as st

from hex_inspector.domain.models import (
    CornerDirection,
    Direction,
    Extent,
    GridSpec,
    HexCoord,
    WorldPoint,
)
from hex_inspector.domain.services import (
    corner_of,
    corner_tiles,
    corner_to_world,
    hex_to_world,
    hexes_in_extent,
    in_range,
    neighbor,
    world_to_hex,
)

ORIGIN = HexCoord(0, 0, 0)
L0 = GridSpec("L0", 40.0)

# Compass bearing of each neighbour, counter-clockwise from east, in degrees.
NEIGHBOUR_ANGLES = {
    Direction.N: 90,
    Direction.NE: 30,
    Direction.SE: -30,
    Direction.S: -90,
    Direction.SW: -150,
    Direction.NW: 150,
}
CORNER_ANGLES = {
    CornerDirection.NE: 60,
    CornerDirection.E: 0,
    CornerDirection.SE: -60,
    CornerDirection.SW: -120,
    CornerDirection.W: 180,
    CornerDirection.NW: 120,
}

sizes = st.floats(min_value=0.005, max_value=1000.0)


@st.composite
def hexes(draw: st.DrawFn) -> HexCoord:
    """Strategy for arbitrary hex coordinates."""
    q = draw(st.integers(min_value=-500, max_value=500))
    r = draw(st.integers(min_value=-500, max_value=500))
    return HexCoord(q, r, -q - r)


def close(a: WorldPoint, b: WorldPoint, tolerance: float = 1e-9) -> bool:
    """Compare points with a tolerance relative to their size."""
    scale = max(1.0, abs(a.x_km), abs(a.y_km))
    return (
        abs(a.x_km - b.x_km) <= tolerance * scale
        and abs(a.y_km - b.y_km) <= tolerance * scale
    )


class TestHexToWorld:
    """Hex centres in km."""

    def test_origin(self) -> None:
        """Hex (0, 0, 0) is centred on the world origin."""
        assert hex_to_world(L0, ORIGIN) == WorldPoint(0.0, 0.0)

    def test_north_neighbour_is_due_north(self) -> None:
        """The N neighbour is one hex size due north."""
        assert hex_to_world(L0, HexCoord(0, -1, 1)) == WorldPoint(0.0, 40.0)

    def test_neighbours_in_compass_directions(self) -> None:
        """Each neighbour is one hex size away in its compass direction."""
        for direction, angle in NEIGHBOUR_ANGLES.items():
            point = hex_to_world(L0, neighbor(ORIGIN, direction))
            expected = WorldPoint(
                40.0 * math.cos(math.radians(angle)),
                40.0 * math.sin(math.radians(angle)),
            )
            assert close(point, expected), direction


class TestWorldToHex:
    """Point-in-hex lookup."""

    @given(hexes(), sizes)
    def test_round_trip(self, tile: HexCoord, size: float) -> None:
        """A hex centre maps back to its hex."""
        spec = GridSpec("test", size)
        assert world_to_hex(spec, hex_to_world(spec, tile)) == tile

    @given(
        hexes(),
        st.floats(min_value=0.0, max_value=0.499),
        st.floats(min_value=0.0, max_value=2 * math.pi),
    )
    def test_points_within_inradius(
        self, tile: HexCoord, fraction: float, angle: float
    ) -> None:
        """Any point closer to a centre than half the hex size lies in that hex."""
        centre = hex_to_world(L0, tile)
        radius = fraction * L0.across_flats_km
        point = WorldPoint(
            centre.x_km + radius * math.cos(angle),
            centre.y_km + radius * math.sin(angle),
        )
        assert world_to_hex(L0, point) == tile

    def test_point_beyond_edge_is_neighbour(self) -> None:
        """A point just past the N edge is in the N neighbour."""
        assert world_to_hex(L0, WorldPoint(0.0, 20.5)) == HexCoord(0, -1, 1)
        assert world_to_hex(L0, WorldPoint(0.0, 19.5)) == ORIGIN


class TestCornerToWorld:
    """Corner positions in km."""

    def test_corners_of_origin(self) -> None:
        """Each corner is one circumradius from the centre at its angle."""
        radius = L0.circumradius_km
        for corner, angle in CORNER_ANGLES.items():
            point = corner_to_world(L0, corner_of(ORIGIN, corner))
            expected = WorldPoint(
                radius * math.cos(math.radians(angle)),
                radius * math.sin(math.radians(angle)),
            )
            assert close(point, expected), corner

    @given(hexes())
    def test_corner_equidistant_from_its_tiles(self, tile: HexCoord) -> None:
        """A corner is one circumradius from each of its three hexes."""
        for corner in CornerDirection:
            address = corner_of(tile, corner)
            point = corner_to_world(L0, address)
            for other in corner_tiles(address):
                centre = hex_to_world(L0, other)
                gap = math.hypot(point.x_km - centre.x_km, point.y_km - centre.y_km)
                assert math.isclose(gap, L0.circumradius_km, rel_tol=1e-9)


class TestHexesInExtent:
    """Hexes whose centre lies in a rectangle."""

    def test_single_hex(self) -> None:
        """A tiny extent around the origin holds only the origin."""
        assert hexes_in_extent(L0, Extent(-1.0, -1.0, 1.0, 1.0)) == [ORIGIN]

    def test_centres_on_boundary_count(self) -> None:
        """Centres exactly on the extent's edge are included."""
        result = hexes_in_extent(L0, Extent(0.0, 0.0, 0.0, 40.0))
        assert result == [HexCoord(0, -1, 1), ORIGIN]

    def test_matches_brute_force(self) -> None:
        """Exactly the hexes with centres inside are listed, ordered by q then r."""
        extent = Extent(-130.0, -95.0, 170.0, 60.0)
        expected = sorted(
            (
                tile
                for tile in in_range(ORIGIN, 20)
                if extent.contains(hex_to_world(L0, tile))
            ),
            key=lambda tile: (tile.q, tile.r),
        )
        assert expected
        assert hexes_in_extent(L0, extent) == expected
