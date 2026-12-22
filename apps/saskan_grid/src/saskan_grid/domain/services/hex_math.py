"""
Hex grid arithmetic in cube coordinates: distance, neighbours, rings.

Every result keeps q + r + s = 0. Directions and layout: ADR-001, ADR-003.
Reference: https://www.redblobgames.com/grids/hexagons/
"""

from saskan_grid.domain.models.direction import Direction
from saskan_grid.domain.models.hex_coord import HexCoord

# The step to the neighbour on each side, indexed by Direction (N, NE, SE,
# S, SW, NW). Layout: saskan_grid.domain.services.layout.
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
    Return the number of steps from one hex to another.

    In cube coordinates this is half the sum of the differences on the
    three axes.

    Example:
        >>> distance(HexCoord(0, 0, 0), HexCoord(3, -1, -2))
        3
    """
    return (abs(a.q - b.q) + abs(a.r - b.r) + abs(a.s - b.s)) // 2


def add(a: HexCoord, b: HexCoord) -> HexCoord:
    """
    Return a + b.

    Example:
        >>> add(HexCoord(1, -1, 0), HexCoord(1, 0, -1))
        HexCoord(2, -1, -1)
    """
    return HexCoord(a.q + b.q, a.r + b.r, a.s + b.s)


def subtract(a: HexCoord, b: HexCoord) -> HexCoord:
    """
    Return a - b.

    Example:
        >>> subtract(HexCoord(2, -1, -1), HexCoord(1, 0, -1))
        HexCoord(1, -1, 0)
    """
    return HexCoord(a.q - b.q, a.r - b.r, a.s - b.s)


def scale(coord: HexCoord, factor: int) -> HexCoord:
    """
    Return the coordinate multiplied by a whole number.

    Example:
        >>> scale(HexCoord(1, -1, 0), 3)
        HexCoord(3, -3, 0)
    """
    return HexCoord(coord.q * factor, coord.r * factor, coord.s * factor)


def neighbor(coord: HexCoord, direction: Direction) -> HexCoord:
    """
    Return the neighbour on one side.

    Raises:
        ValueError: If ``direction`` is not a Direction.

    Example:
        >>> neighbor(HexCoord(0, 0, 0), Direction.N)
        HexCoord(0, -1, 1)
    """
    if not isinstance(direction, Direction):
        raise ValueError(
            f"direction must be a Direction enum, got {type(direction).__name__}"
        )
    return add(coord, DIRECTION_VECTORS[direction])


def all_neighbors(coord: HexCoord) -> list[HexCoord]:
    """
    Return the six neighbours, clockwise from N.

    Example:
        >>> len(all_neighbors(HexCoord(0, 0, 0)))
        6
    """
    return [add(coord, step) for step in DIRECTION_VECTORS]


def in_range(center: HexCoord, radius: int) -> list[HexCoord]:
    """
    Return every hex within ``radius`` steps of the centre, the centre included.

    They come as a spiral: the centre, then each ring outward, clockwise
    from the ring's N hex.

    Raises:
        ValueError: If radius is negative.

    Example:
        >>> origin = HexCoord(0, 0, 0)
        >>> in_range(origin, 0)
        [HexCoord(0, 0, 0)]
        >>> len(in_range(origin, 1)), len(in_range(origin, 2))
        (7, 19)
    """
    if radius < 0:
        raise ValueError(f"radius must be non-negative, got {radius}")
    results: list[HexCoord] = [center]
    for ring in range(1, radius + 1):
        current = add(center, scale(DIRECTION_VECTORS[Direction.N], ring))
        # Six sides of ``ring`` steps each; from the N hex the first runs SE.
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
