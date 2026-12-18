"""Tests for GridSpec, WorldPoint and Extent."""

import math

import pytest

from hex_inspector.domain.models import Extent, GridSpec, WorldPoint


class TestGridSpec:
    """GridSpec validation and derived values."""

    def test_valid(self) -> None:
        """A named level with a positive size is valid."""
        spec = GridSpec("L0", 40.0)
        assert spec.level == "L0"
        assert spec.across_flats_km == 40.0

    def test_circumradius(self) -> None:
        """Centre-to-corner distance is across-flats / sqrt(3)."""
        assert math.isclose(GridSpec("L0", 40.0).circumradius_km, 40 / math.sqrt(3))

    @pytest.mark.parametrize("size", [0.0, -1.0, math.inf, math.nan])
    def test_rejects_bad_size(self, size: float) -> None:
        """Size must be a positive finite number."""
        with pytest.raises(ValueError, match="across_flats_km"):
            GridSpec("L0", size)

    def test_rejects_empty_level(self) -> None:
        """Level must be named."""
        with pytest.raises(ValueError, match="level"):
            GridSpec("", 40.0)


class TestExtent:
    """Extent validation and containment."""

    def test_contains_inside_and_on_edge(self) -> None:
        """Points inside or on the edge are contained."""
        extent = Extent(-10.0, -5.0, 10.0, 5.0)
        assert extent.contains(WorldPoint(0.0, 0.0))
        assert extent.contains(WorldPoint(10.0, -5.0))
        assert not extent.contains(WorldPoint(10.1, 0.0))
        assert not extent.contains(WorldPoint(0.0, -5.1))

    def test_degenerate_allowed(self) -> None:
        """A zero-size extent is valid."""
        assert Extent(1.0, 1.0, 1.0, 1.0).contains(WorldPoint(1.0, 1.0))

    def test_rejects_min_x_above_max(self) -> None:
        """min_x_km may not exceed max_x_km."""
        with pytest.raises(ValueError, match="min_x_km"):
            Extent(1.0, 0.0, 0.0, 0.0)

    def test_rejects_min_y_above_max(self) -> None:
        """min_y_km may not exceed max_y_km."""
        with pytest.raises(ValueError, match="min_y_km"):
            Extent(0.0, 1.0, 0.0, 0.0)

    def test_rejects_non_finite(self) -> None:
        """Bounds must be finite."""
        with pytest.raises(ValueError, match="max_y_km"):
            Extent(0.0, 0.0, 1.0, math.inf)
