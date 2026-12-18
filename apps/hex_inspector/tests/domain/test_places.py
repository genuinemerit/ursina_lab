"""Tests for edge and corner addressing and adjacency (ADR-005 §3)."""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from hex_inspector.domain.models import (
    Corner,
    CornerDirection,
    Direction,
    Edge,
    GridSpec,
    HexCoord,
)
from hex_inspector.domain.services import (
    corner_edges,
    corner_of,
    corner_tiles,
    edge_corners,
    edge_of,
    edge_tiles,
    hex_to_world,
    in_range,
    neighbor,
    opposite,
    tile_corners,
    tile_edges,
)

ORIGIN = HexCoord(0, 0, 0)
SPEC = GridSpec("test", 40.0)
REGION = in_range(ORIGIN, 10)

# Corner angles in degrees, measured counter-clockwise from east.
CORNER_ANGLES = {
    CornerDirection.NE: 60,
    CornerDirection.E: 0,
    CornerDirection.SE: 300,
    CornerDirection.SW: 240,
    CornerDirection.W: 180,
    CornerDirection.NW: 120,
}


@st.composite
def hexes(draw: st.DrawFn) -> HexCoord:
    """Strategy for arbitrary hex coordinates."""
    q = draw(st.integers(min_value=-500, max_value=500))
    r = draw(st.integers(min_value=-500, max_value=500))
    return HexCoord(q, r, -q - r)


def tiles_touching_corner(
    tile: HexCoord, corner: CornerDirection
) -> frozenset[HexCoord]:
    """Find the hexes meeting at a corner from geometry alone (independent oracle)."""
    centre = hex_to_world(SPEC, tile)
    radius = SPEC.circumradius_km
    angle = math.radians(CORNER_ANGLES[corner])
    x = centre.x_km + radius * math.cos(angle)
    y = centre.y_km + radius * math.sin(angle)
    touching = set()
    for candidate in in_range(tile, 1):
        c = hex_to_world(SPEC, candidate)
        if math.isclose(math.hypot(c.x_km - x, c.y_km - y), radius):
            touching.add(candidate)
    return frozenset(touching)


class TestEdgeAndCornerModels:
    """Owned-address validation."""

    @pytest.mark.parametrize("direction", [Direction.N, Direction.NE, Direction.SE])
    def test_edge_accepts_owned_sides(self, direction: Direction) -> None:
        """N, NE and SE are owned sides."""
        assert Edge(ORIGIN, direction).direction == direction

    @pytest.mark.parametrize("direction", [Direction.S, Direction.SW, Direction.NW])
    def test_edge_rejects_other_sides(self, direction: Direction) -> None:
        """S, SW and NW belong to a neighbour."""
        with pytest.raises(ValueError, match="edge_of"):
            Edge(ORIGIN, direction)

    def test_edge_rejects_plain_int(self) -> None:
        """A plain int is not a Direction."""
        with pytest.raises(ValueError):
            Edge(ORIGIN, 0)  # type: ignore[arg-type]

    @pytest.mark.parametrize("side", [CornerDirection.E, CornerDirection.W])
    def test_corner_accepts_owned_sides(self, side: CornerDirection) -> None:
        """E and W are owned corners."""
        assert Corner(ORIGIN, side).side == side

    @pytest.mark.parametrize(
        "side",
        [
            CornerDirection.NE,
            CornerDirection.SE,
            CornerDirection.SW,
            CornerDirection.NW,
        ],
    )
    def test_corner_rejects_other_sides(self, side: CornerDirection) -> None:
        """NE, SE, SW and NW corners belong to a neighbour."""
        with pytest.raises(ValueError, match="corner_of"):
            Corner(ORIGIN, side)

    def test_corner_rejects_plain_int(self) -> None:
        """A plain int is not a CornerDirection."""
        with pytest.raises(ValueError):
            Corner(ORIGIN, 1)  # type: ignore[arg-type]


class TestOwnership:
    """Every edge and corner has exactly one address."""

    def test_known_edges(self) -> None:
        """Unowned sides map to the neighbour's opposite side."""
        assert edge_of(ORIGIN, Direction.N) == Edge(ORIGIN, Direction.N)
        assert edge_of(ORIGIN, Direction.S) == Edge(HexCoord(0, 1, -1), Direction.N)
        assert edge_of(ORIGIN, Direction.SW) == Edge(HexCoord(-1, 1, 0), Direction.NE)
        assert edge_of(ORIGIN, Direction.NW) == Edge(HexCoord(-1, 0, 1), Direction.SE)

    def test_known_corners(self) -> None:
        """Unowned corners map to a neighbour's E or W corner."""
        e, w = CornerDirection.E, CornerDirection.W
        assert corner_of(ORIGIN, CornerDirection.E) == Corner(ORIGIN, e)
        assert corner_of(ORIGIN, CornerDirection.NE) == Corner(HexCoord(1, -1, 0), w)
        assert corner_of(ORIGIN, CornerDirection.SE) == Corner(HexCoord(1, 0, -1), w)
        assert corner_of(ORIGIN, CornerDirection.SW) == Corner(HexCoord(-1, 1, 0), e)
        assert corner_of(ORIGIN, CornerDirection.NW) == Corner(HexCoord(-1, 0, 1), e)

    @given(hexes())
    def test_edge_same_from_both_sides(self, tile: HexCoord) -> None:
        """A side has the same address seen from either hex."""
        for direction in Direction:
            other = neighbor(tile, direction)
            assert edge_of(tile, direction) == edge_of(other, opposite(direction))

    @given(hexes())
    def test_corner_same_from_all_three_tiles(self, tile: HexCoord) -> None:
        """A corner has the same address seen from each of its three hexes."""
        for corner in CornerDirection:
            address = corner_of(tile, corner)
            for other in corner_tiles(address):
                assert address in tile_corners(other)

    def test_region_edges_unique(self) -> None:
        """Distinct edges match distinct pairs of neighbouring hexes."""
        edges = {edge for tile in REGION for edge in tile_edges(tile)}
        pairs = {
            frozenset((tile, neighbor(tile, direction)))
            for tile in REGION
            for direction in Direction
        }
        assert len(edges) == len(pairs)
        assert {frozenset(edge_tiles(edge)) for edge in edges} == pairs

    def test_region_corners_unique(self) -> None:
        """Distinct corners match distinct triples of hexes found by geometry."""
        corners = {corner for tile in REGION for corner in tile_corners(tile)}
        triples = {
            tiles_touching_corner(tile, corner)
            for tile in REGION
            for corner in CornerDirection
        }
        assert len(corners) == len(triples)
        assert {frozenset(corner_tiles(corner)) for corner in corners} == triples

    def test_three_edges_and_two_corners_per_hex(self) -> None:
        """Each hex owns exactly 3 edges and 2 corners."""
        for tile in REGION:
            owned_edges = [e for e in tile_edges(tile) if e.tile == tile]
            owned_corners = [c for c in tile_corners(tile) if c.tile == tile]
            assert len(owned_edges) == 3
            assert len(owned_corners) == 2


class TestAdjacency:
    """Tiles, edges and corners agree with each other."""

    def test_edge_tiles(self) -> None:
        """An edge lies between its owner and the neighbour on that side."""
        edge = Edge(ORIGIN, Direction.NE)
        assert edge_tiles(edge) == (ORIGIN, HexCoord(1, -1, 0))

    def test_edge_corners_of_north_edge(self) -> None:
        """The N edge runs from the NW corner to the NE corner."""
        assert edge_corners(Edge(ORIGIN, Direction.N)) == (
            corner_of(ORIGIN, CornerDirection.NW),
            corner_of(ORIGIN, CornerDirection.NE),
        )

    def test_corner_tiles_of_east_corner(self) -> None:
        """The E corner joins the owner and its NE and SE neighbours."""
        assert corner_tiles(Corner(ORIGIN, CornerDirection.E)) == (
            ORIGIN,
            HexCoord(1, -1, 0),
            HexCoord(1, 0, -1),
        )

    def test_corner_edges_of_west_corner(self) -> None:
        """The W corner joins the owner's SW and NW sides and one more edge."""
        assert corner_edges(Corner(ORIGIN, CornerDirection.W)) == (
            Edge(HexCoord(-1, 1, 0), Direction.NE),
            Edge(HexCoord(-1, 0, 1), Direction.SE),
            Edge(HexCoord(-1, 1, 0), Direction.N),
        )

    @given(hexes())
    def test_corner_edges_end_at_corner(self, tile: HexCoord) -> None:
        """Each edge meeting at a corner has that corner as one end."""
        for corner in tile_corners(tile):
            edges = corner_edges(corner)
            assert len(set(edges)) == 3
            for edge in edges:
                assert corner in edge_corners(edge)

    @given(hexes())
    def test_edge_corners_list_the_edge(self, tile: HexCoord) -> None:
        """Each end of an edge lists that edge among its edges."""
        for edge in tile_edges(tile):
            for corner in edge_corners(edge):
                assert edge in corner_edges(corner)

    @given(hexes())
    def test_edge_tiles_meet_at_its_corners(self, tile: HexCoord) -> None:
        """Both hexes of an edge meet at each of the edge's corners."""
        for edge in tile_edges(tile):
            for corner in edge_corners(edge):
                assert set(edge_tiles(edge)) <= set(corner_tiles(corner))

    @given(hexes())
    def test_tile_lists_are_complete(self, tile: HexCoord) -> None:
        """A hex has 6 distinct edges and 6 distinct corners, all touching it."""
        edges = tile_edges(tile)
        corners = tile_corners(tile)
        assert len(set(edges)) == 6
        assert len(set(corners)) == 6
        assert all(tile in edge_tiles(edge) for edge in edges)
        assert all(tile in corner_tiles(corner) for corner in corners)
