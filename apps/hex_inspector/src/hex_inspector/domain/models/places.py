"""
Edges and corners of the hex grid, each with exactly one address (ADR-005 §3).

- Each hex owns its N, NE and SE edges: an edge is ``Edge(tile, direction)``.
- Each hex owns its E and W corners: a corner is ``Corner(tile, side)``.

In a flat-top grid this gives every edge and every corner exactly one owner.
Use ``hex_inspector.domain.services.places`` to find the address of any side
or corner of any hex.
"""

from dataclasses import dataclass

from hex_inspector.domain.models.direction import CornerDirection, Direction
from hex_inspector.domain.models.hex_coord import HexCoord

OWNED_EDGE_DIRECTIONS: tuple[Direction, ...] = (Direction.N, Direction.NE, Direction.SE)
OWNED_CORNER_SIDES: tuple[CornerDirection, ...] = (CornerDirection.E, CornerDirection.W)


@dataclass(frozen=True, slots=True)
class Edge:
    """
    The side shared by two hexes, addressed by the hex that owns it.

    Attributes:
        tile: The owning hex.
        direction: The owned side: N, NE or SE.

    Raises:
        ValueError: If direction is not a Direction or is not an owned side.
    """

    tile: HexCoord
    direction: Direction

    def __post_init__(self) -> None:
        """Reject sides the tile does not own."""
        if (
            not isinstance(self.direction, Direction)
            or self.direction not in OWNED_EDGE_DIRECTIONS
        ):
            raise ValueError(
                f"An edge is owned through N, NE or SE, got {self.direction!r}; "
                "use edge_of() to address any other side"
            )


@dataclass(frozen=True, slots=True)
class Corner:
    """
    The point where three hexes meet, addressed by the hex that owns it.

    Attributes:
        tile: The owning hex.
        side: The owned corner: E or W.

    Raises:
        ValueError: If side is not a CornerDirection or is not an owned corner.
    """

    tile: HexCoord
    side: CornerDirection

    def __post_init__(self) -> None:
        """Reject corners the tile does not own."""
        if (
            not isinstance(self.side, CornerDirection)
            or self.side not in OWNED_CORNER_SIDES
        ):
            raise ValueError(
                f"A corner is owned through E or W, got {self.side!r}; "
                "use corner_of() to address any other corner"
            )
