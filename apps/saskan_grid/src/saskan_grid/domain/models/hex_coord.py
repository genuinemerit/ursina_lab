"""
A hex position in cube coordinates (q, r, s), where q + r + s = 0 (ADR-001).

The names q, r, s are deliberately not x, y, z: cube axes are not the world
km axes (x east, y north). See ``saskan_grid.domain.services.layout``.

Reference: https://www.redblobgames.com/grids/hexagons/
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HexCoord:
    """
    A hex position; three axes keep distance and neighbours simple.

    Attributes:
        q: Column, counting east.
        r: Counts south within a column.
        s: Always -q - r.

    Example:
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
        """Return ``HexCoord(q, r, s)``."""
        return f"HexCoord({self.q}, {self.r}, {self.s})"
