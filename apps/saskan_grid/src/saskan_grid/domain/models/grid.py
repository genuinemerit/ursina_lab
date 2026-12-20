"""
Grid levels and the world km frame (ADR-006).

The world frame is fixed: x east, y north, in km, with the origin at the
centre of the Saskan map (``map_data/references/Saskan_map.jpg``). Every level
uses flat-top hexes centred on that origin, so a level is described by its name
and hex size only.
Hex sizes and extents are configuration; see ``infrastructure/config``.
"""

import math
from dataclasses import dataclass


def _require_finite(name: str, value: float) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}")


@dataclass(frozen=True, slots=True)
class GridSpec:
    """
    One grid level.

    Attributes:
        level: Level name, e.g. "L0".
        across_flats_km: Hex size, flat side to flat side, in km.

    Raises:
        ValueError: If level is empty or the size is not a positive number.
    """

    level: str
    across_flats_km: float

    def __post_init__(self) -> None:
        """Validate the level name and size."""
        if not self.level:
            raise ValueError("level must be a non-empty name")
        _require_finite("across_flats_km", self.across_flats_km)
        if self.across_flats_km <= 0:
            raise ValueError(
                f"across_flats_km must be positive, got {self.across_flats_km}"
            )

    @property
    def circumradius_km(self) -> float:
        """Distance from a hex centre to any of its corners, in km."""
        return self.across_flats_km / math.sqrt(3)


@dataclass(frozen=True, slots=True)
class WorldPoint:
    """A position in the world frame: km east and km north of the origin."""

    x_km: float
    y_km: float


@dataclass(frozen=True, slots=True)
class Extent:
    """
    A rectangle in the world frame, in km. Edges are inclusive.

    Raises:
        ValueError: If a bound is not finite or a minimum exceeds its maximum.
    """

    min_x_km: float
    min_y_km: float
    max_x_km: float
    max_y_km: float

    def __post_init__(self) -> None:
        """Validate the bounds."""
        for name in ("min_x_km", "min_y_km", "max_x_km", "max_y_km"):
            _require_finite(name, getattr(self, name))
        if self.min_x_km > self.max_x_km:
            raise ValueError(
                f"min_x_km ({self.min_x_km}) exceeds max_x_km ({self.max_x_km})"
            )
        if self.min_y_km > self.max_y_km:
            raise ValueError(
                f"min_y_km ({self.min_y_km}) exceeds max_y_km ({self.max_y_km})"
            )

    def contains(self, point: WorldPoint) -> bool:
        """Return True if the point lies inside the rectangle or on its edge."""
        return (
            self.min_x_km <= point.x_km <= self.max_x_km
            and self.min_y_km <= point.y_km <= self.max_y_km
        )
