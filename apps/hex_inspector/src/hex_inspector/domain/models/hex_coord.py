"""
Hexagonal coordinate using cube coordinate system.

This module provides the HexCoord class for representing positions on a
hexagonal grid using cube coordinates (x, y, z) where x + y + z = 0.

Reference: https://www.redblobgames.com/grids/hexagons/
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HexCoord:
    """
    Immutable hexagonal coordinate using cube coordinate system.

    Cube coordinates use three axes (x, y, z) with the constraint that
    x + y + z = 0. This enables simple algorithms for distance calculation,
    neighbor finding, and other hex grid operations.

    Attributes:
        x: The x-axis coordinate.
        y: The y-axis coordinate.
        z: The z-axis coordinate (constrained: z = -x - y).

    Example:
        >>> origin = HexCoord(0, 0, 0)
        >>> east_neighbor = HexCoord(1, -1, 0)
        >>> invalid = HexCoord(1, 1, 1)  # Raises ValueError
    """

    x: int
    y: int
    z: int

    def __post_init__(self) -> None:
        """Validate the cube coordinate invariant."""
        if self.x + self.y + self.z != 0:
            raise ValueError(
                f"Cube coordinates must satisfy x + y + z = 0, "
                f"got x={self.x}, y={self.y}, z={self.z} "
                f"(sum={self.x + self.y + self.z})"
            )

    def __repr__(self) -> str:
        """Return a clear string representation for debugging."""
        return f"HexCoord({self.x}, {self.y}, {self.z})"
