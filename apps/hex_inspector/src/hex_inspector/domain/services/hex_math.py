"""
Hexagonal grid mathematics using cube coordinates.

This module provides functions for hex grid operations including distance
calculation, neighbor finding, and coordinate arithmetic. All operations
maintain the cube coordinate invariant (q + r + s = 0).

Reference: https://www.redblobgames.com/grids/hexagons/
"""

from hex_inspector.domain.models.direction import Direction
from hex_inspector.domain.models.hex_coord import HexCoord

# Direction vectors indexed by Direction (N, NE, SE, S, SW, NW).
# Each vector is the coordinate offset to the neighbour on that side.
# Layout: see hex_inspector.domain.services.layout.
DIRECTION_VECTORS: tuple[HexCoord, ...] = (
    HexCoord(0, -1, +1),  # N
    HexCoord(+1, -1, 0),  # NE
    HexCoord(+1, 0, -1),  # SE
    HexCoord(0, +1, -1),  # S
    HexCoord(-1, +1, 0),  # SW
    HexCoord(-1, 0, +1),  # NW
)


def opposite(direction: Direction) -> Direction:
    """
    Return the direction pointing the other way.

    Example:
        >>> opposite(Direction.N)
        <Direction.S: 3>
    """
    return Direction((direction + 3) % 6)


def distance(a: HexCoord, b: HexCoord) -> int:
    """
    Calculate the Manhattan distance between two hex coordinates.

    In cube coordinates, the distance is half the sum of absolute differences
    across all three axes.

    Formula: distance = (|q1 - q2| + |r1 - r2| + |s1 - s2|) / 2

    Args:
        a: The first hex coordinate.
        b: The second hex coordinate.

    Returns:
        The number of steps to move from a to b.

    Example:
        >>> origin = HexCoord(0, 0, 0)
        >>> target = HexCoord(3, -1, -2)
        >>> distance(origin, target)
        3
    """
    return (abs(a.q - b.q) + abs(a.r - b.r) + abs(a.s - b.s)) // 2


def add(a: HexCoord, b: HexCoord) -> HexCoord:
    """
    Add two hex coordinates.

    Args:
        a: The first hex coordinate.
        b: The second hex coordinate.

    Returns:
        A new HexCoord representing the sum.

    Example:
        >>> coord = HexCoord(1, -1, 0)
        >>> offset = HexCoord(1, 0, -1)
        >>> add(coord, offset)
        HexCoord(2, -1, -1)
    """
    return HexCoord(a.q + b.q, a.r + b.r, a.s + b.s)


def subtract(a: HexCoord, b: HexCoord) -> HexCoord:
    """
    Subtract one hex coordinate from another.

    Args:
        a: The hex coordinate to subtract from.
        b: The hex coordinate to subtract.

    Returns:
        A new HexCoord representing the difference (a - b).

    Example:
        >>> coord = HexCoord(2, -1, -1)
        >>> offset = HexCoord(1, 0, -1)
        >>> subtract(coord, offset)
        HexCoord(1, -1, 0)
    """
    return HexCoord(a.q - b.q, a.r - b.r, a.s - b.s)


def scale(coord: HexCoord, factor: int) -> HexCoord:
    """
    Scale a hex coordinate by an integer factor.

    Args:
        coord: The hex coordinate to scale.
        factor: The scaling factor.

    Returns:
        A new HexCoord with all components multiplied by factor.

    Example:
        >>> direction = HexCoord(1, -1, 0)
        >>> scale(direction, 3)
        HexCoord(3, -3, 0)
    """
    return HexCoord(coord.q * factor, coord.r * factor, coord.s * factor)


def neighbor(coord: HexCoord, direction: Direction) -> HexCoord:
    """
    Get the neighbor of a hex coordinate in the given direction.

    Args:
        coord: The hex coordinate to find a neighbor of.
        direction: The direction to the neighbor (Direction enum).

    Returns:
        The neighboring HexCoord in the specified direction.

    Raises:
        ValueError: If direction is not a valid Direction enum value.

    Example:
        >>> origin = HexCoord(0, 0, 0)
        >>> neighbor(origin, Direction.N)
        HexCoord(0, -1, 1)
    """
    if not isinstance(direction, Direction):
        raise ValueError(
            f"direction must be a Direction enum, got {type(direction).__name__}"
        )
    return add(coord, DIRECTION_VECTORS[direction])


def all_neighbors(coord: HexCoord) -> list[HexCoord]:
    """
    Get all six neighbors of a hex coordinate.

    Returns neighbors in Direction order: clockwise starting from N.

    Args:
        coord: The hex coordinate to find neighbors of.

    Returns:
        A list of 6 HexCoord objects representing all neighbors.

    Example:
        >>> origin = HexCoord(0, 0, 0)
        >>> neighbors = all_neighbors(origin)
        >>> len(neighbors)
        6
    """
    return [add(coord, direction_vec) for direction_vec in DIRECTION_VECTORS]


def in_range(center: HexCoord, radius: int) -> list[HexCoord]:
    """
    Get all coordinates within a given radius of the center.

    Returns coordinates in spiral order from center outward,
    with each ring traversed clockwise starting from N.

    Args:
        center: The center hex coordinate.
        radius: The maximum distance from center (inclusive).

    Returns:
        A list of HexCoord objects within the specified radius,
        ordered as a spiral from center outward.

    Raises:
        ValueError: If radius is negative.

    Example:
        >>> origin = HexCoord(0, 0, 0)
        >>> in_range(origin, 0)
        [HexCoord(0, 0, 0)]
        >>> len(in_range(origin, 1))
        7
        >>> len(in_range(origin, 2))
        19
    """
    if radius < 0:
        raise ValueError(f"radius must be non-negative, got {radius}")

    results: list[HexCoord] = [center]

    # For each ring from 1 to radius
    for ring in range(1, radius + 1):
        # Start 'ring' steps due N of the center
        current = add(center, scale(DIRECTION_VECTORS[Direction.N], ring))

        # Walk clockwise around the ring in 6 segments of 'ring' steps.
        # From the N position the first segment runs SE towards NE.
        for direction in (
            Direction.SE,
            Direction.S,
            Direction.SW,
            Direction.NW,
            Direction.N,
            Direction.NE,
        ):
            for _ in range(ring):
                results.append(current)
                current = add(current, DIRECTION_VECTORS[direction])

    return results
