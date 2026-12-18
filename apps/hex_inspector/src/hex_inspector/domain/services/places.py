"""
Addressing and adjacency of tiles, edges and corners (ADR-005 §3).

Every side and corner of every hex has exactly one address: the ``Edge`` or
``Corner`` of the hex that owns it. ``edge_of`` and ``corner_of`` turn any
(hex, side) or (hex, corner) into that address.

Numbering (see ``direction.py``): corner ``i`` of a hex sits where edge ``i``
ends and edge ``i + 1`` begins, between the neighbours in directions ``i`` and
``i + 1``. The functions below rely on that rule.
"""

from hex_inspector.domain.models.direction import CornerDirection, Direction
from hex_inspector.domain.models.hex_coord import HexCoord
from hex_inspector.domain.models.places import (
    OWNED_EDGE_DIRECTIONS,
    Corner,
    Edge,
)
from hex_inspector.domain.services.hex_math import neighbor, opposite

# How each corner of a hex maps to its owner: the step to the owning neighbour
# (None for the hex itself) and the owner's corner (E or W).
_CORNER_OWNERS: dict[CornerDirection, tuple[Direction | None, CornerDirection]] = {
    CornerDirection.NE: (Direction.NE, CornerDirection.W),
    CornerDirection.E: (None, CornerDirection.E),
    CornerDirection.SE: (Direction.SE, CornerDirection.W),
    CornerDirection.SW: (Direction.SW, CornerDirection.E),
    CornerDirection.W: (None, CornerDirection.W),
    CornerDirection.NW: (Direction.NW, CornerDirection.E),
}


def edge_of(tile: HexCoord, direction: Direction) -> Edge:
    """
    Return the address of a side of a hex.

    Sides N, NE and SE belong to the hex itself; any other side belongs to
    the neighbour on that side, which sees it from the opposite direction.

    Example:
        >>> edge_of(HexCoord(0, 0, 0), Direction.S)
        Edge(tile=HexCoord(0, 1, -1), direction=<Direction.N: 0>)
    """
    if direction in OWNED_EDGE_DIRECTIONS:
        return Edge(tile, direction)
    return Edge(neighbor(tile, direction), opposite(direction))


def corner_of(tile: HexCoord, corner: CornerDirection) -> Corner:
    """
    Return the address of a corner of a hex.

    Corners E and W belong to the hex itself; each other corner is the E or W
    corner of one neighbour.

    Example:
        >>> corner_of(HexCoord(0, 0, 0), CornerDirection.NE)
        Corner(tile=HexCoord(1, -1, 0), side=<CornerDirection.W: 4>)
    """
    step, side = _CORNER_OWNERS[corner]
    owner = tile if step is None else neighbor(tile, step)
    return Corner(owner, side)


def tile_edges(tile: HexCoord) -> tuple[Edge, ...]:
    """Return the six edges of a hex, in Direction order (N first)."""
    return tuple(edge_of(tile, direction) for direction in Direction)


def tile_corners(tile: HexCoord) -> tuple[Corner, ...]:
    """Return the six corners of a hex, in CornerDirection order (NE first)."""
    return tuple(corner_of(tile, corner) for corner in CornerDirection)


def edge_tiles(edge: Edge) -> tuple[HexCoord, HexCoord]:
    """Return the two hexes on either side of an edge: owner first."""
    return edge.tile, neighbor(edge.tile, edge.direction)


def edge_corners(edge: Edge) -> tuple[Corner, Corner]:
    """
    Return the two ends of an edge, clockwise around the owning hex.

    Rivers flow along edges from one of these corners to the other.
    """
    start = CornerDirection((edge.direction - 1) % 6)
    end = CornerDirection(edge.direction)
    return corner_of(edge.tile, start), corner_of(edge.tile, end)


def corner_tiles(corner: Corner) -> tuple[HexCoord, HexCoord, HexCoord]:
    """Return the three hexes meeting at a corner: owner first."""
    i = corner.side
    return (
        corner.tile,
        neighbor(corner.tile, Direction(i)),
        neighbor(corner.tile, Direction((i + 1) % 6)),
    )


def corner_edges(corner: Corner) -> tuple[Edge, Edge, Edge]:
    """
    Return the three edges meeting at a corner.

    The first two are sides of the owning hex; the third lies between the
    other two hexes. Rivers join at corners.
    """
    i = corner.side
    first_neighbor = neighbor(corner.tile, Direction(i))
    return (
        edge_of(corner.tile, Direction(i)),
        edge_of(corner.tile, Direction((i + 1) % 6)),
        edge_of(first_neighbor, Direction((i + 2) % 6)),
    )
