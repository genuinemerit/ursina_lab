"""
Hexagonal coordinate using cube coordinate system.

This module provides the HexCoord class for representing positions on a
hexagonal grid using cube coordinates (q, r, s) where q + r + s = 0.

The names q, r, s are deliberately not x, y, z: cube axes are not the world
km axes (x east, y north). See ``saskan_grid.domain.services.layout``.

Reference: https://www.redblobgames.com/grids/hexagons/
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HexCoord:
    """
    Immutable hexagonal coordinate using cube coordinate system.

    Cube coordinates use three axes (q, r, s) with the constraint that
    q + r + s = 0. This enables simple algorithms for distance calculation,
    neighbor finding, and other hex grid operations.

    Attributes:
        q: The q-axis coordinate.
        r: The r-axis coordinate.
        s: The s-axis coordinate (constrained: s = -q - r).

    Example:
        >>> origin = HexCoord(0, 0, 0)
        >>> north_neighbor = HexCoord(0, -1, 1)
        >>> HexCoord(1, 1, 1)  # doctest: +ELLIPSIS
        Traceback (most recent call last):
        ValueError: Cube coordinates must satisfy q + r + s = 0, ...
    """

    q: int
    r: int
    s: int

    def __post_init__(self) -> None:
        """Validate the cube coordinate invariant."""
        if self.q + self.r + self.s != 0:
            raise ValueError(
                f"Cube coordinates must satisfy q + r + s = 0, "
                f"got q={self.q}, r={self.r}, s={self.s} "
                f"(sum={self.q + self.r + self.s})"
            )

    @classmethod
    def from_axial(cls, q: int, r: int) -> "HexCoord":
        """
        Return the hex at axial (q, r); s follows from q + r + s = 0.

        Example:
            >>> HexCoord.from_axial(2, -3)
            HexCoord(2, -3, 1)
        """
        return cls(q, r, -q - r)

    def __repr__(self) -> str:
        """Return a clear string representation for debugging."""
        return f"HexCoord({self.q}, {self.r}, {self.s})"
