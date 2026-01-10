"""
Hexagonal grid mathematics using cube coordinates.

This module provides functions for hex grid operations including distance
calculation, neighbor finding, and coordinate arithmetic. All operations
maintain the cube coordinate invariant (x + y + z = 0).

Reference: https://www.redblobgames.com/grids/hexagons/
"""

from enum import IntEnum

from hex_inspector.domain.models.hex_coord import HexCoord


class Direction(IntEnum):
    """
    Six directions for flat-top hexagons, clockwise from East.

    The directions are ordered clockwise starting from East (right),
    which is the conventional ordering for hex grid algorithms.
    """

    E = 0  # East
    SE = 1  # Southeast
    SW = 2  # Southwest
    W = 3  # West
    NW = 4  # Northwest
    NE = 5  # Northeast


# Direction vectors indexed by Direction enum.
# Each vector represents the coordinate offset to reach a neighbor.
DIRECTION_VECTORS: tuple[HexCoord, ...] = (
    HexCoord(+1, -1, 0),  # E
    HexCoord(+1, 0, -1),  # SE
    HexCoord(0, +1, -1),  # SW
    HexCoord(-1, +1, 0),  # W
    HexCoord(-1, 0, +1),  # NW
    HexCoord(0, -1, +1),  # NE
)


def distance(a: HexCoord, b: HexCoord) -> int:
    """
    Calculate the Manhattan distance between two hex coordinates.

    In cube coordinates, the distance is half the sum of absolute differences
    across all three axes.

    Formula: distance = (|x1 - x2| + |y1 - y2| + |z1 - z2|) / 2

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
    return (abs(a.x - b.x) + abs(a.y - b.y) + abs(a.z - b.z)) // 2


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
    return HexCoord(a.x + b.x, a.y + b.y, a.z + b.z)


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
    return HexCoord(a.x - b.x, a.y - b.y, a.z - b.z)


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
    return HexCoord(coord.x * factor, coord.y * factor, coord.z * factor)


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
        >>> neighbor(origin, Direction.E)
        HexCoord(1, -1, 0)
    """
    if not isinstance(direction, Direction):
        raise ValueError(
            f"direction must be a Direction enum, got {type(direction).__name__}"
        )
    return add(coord, DIRECTION_VECTORS[direction])


def all_neighbors(coord: HexCoord) -> list[HexCoord]:
    """
    Get all six neighbors of a hex coordinate.

    Returns neighbors in clockwise order starting from East.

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
    with each ring traversed clockwise starting from East.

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
        # Start at the East neighbor, 'ring' steps away
        current = add(center, scale(DIRECTION_VECTORS[Direction.E], ring))

        # Walk around the ring in 6 segments
        # Each segment follows one direction for 'ring' steps
        # We start facing SW (after arriving from E) and rotate clockwise
        for direction in (
            Direction.SW,
            Direction.W,
            Direction.NW,
            Direction.NE,
            Direction.E,
            Direction.SE,
        ):
            for _ in range(ring):
                results.append(current)
                current = add(current, DIRECTION_VECTORS[direction])

    return results
