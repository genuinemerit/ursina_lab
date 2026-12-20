"""Tests for hex_math service functions."""

import pytest
from hypothesis import given
from hypothesis.strategies import integers

from saskan_grid.domain.models import HexCoord
from saskan_grid.domain.services import (
    Direction,
    DIRECTION_VECTORS,
    add,
    all_neighbors,
    distance,
    in_range,
    neighbor,
    opposite,
    scale,
    subtract,
)


class TestDistance:
    """Tests for distance calculation."""

    def test_distance_to_self(self) -> None:
        """Distance from coordinate to itself is 0."""
        coord = HexCoord(3, -1, -2)
        assert distance(coord, coord) == 0

    def test_distance_from_origin(self) -> None:
        """Known distance from origin."""
        origin = HexCoord(0, 0, 0)
        target = HexCoord(3, -1, -2)
        assert distance(origin, target) == 3

    def test_distance_symmetric(self) -> None:
        """Distance is symmetric: d(a, b) = d(b, a)."""
        first = HexCoord(1, -2, 1)
        second = HexCoord(3, -1, -2)
        assert distance(first, second) == distance(second, first)

    def test_distance_known_value(self) -> None:
        """Verify specific distance calculation from the DD-002 spec."""
        a = HexCoord(1, -2, 1)
        b = HexCoord(3, -1, -2)
        # |1-3| + |-2-(-1)| + |1-(-2)| = 2 + 1 + 3 = 6, 6/2 = 3
        assert distance(a, b) == 3

    def test_distance_negative_coordinates(self) -> None:
        """Distance works with negative coordinates."""
        a = HexCoord(-3, 2, 1)
        b = HexCoord(2, -1, -1)
        # |(-3)-2| + |2-(-1)| + |1-(-1)| = 5 + 3 + 2 = 10, 10/2 = 5
        assert distance(a, b) == 5

    def test_distance_one_step(self) -> None:
        """Distance to immediate neighbor is 1."""
        origin = HexCoord(0, 0, 0)
        north = HexCoord(0, -1, 1)
        assert distance(origin, north) == 1

    @given(
        integers(min_value=-100, max_value=100), integers(min_value=-100, max_value=100)
    )
    def test_distance_non_negative(self, q: int, r: int) -> None:
        """Distance is always non-negative."""
        origin = HexCoord(0, 0, 0)
        target = HexCoord(q, r, -q - r)
        assert distance(origin, target) >= 0


class TestNeighbor:
    """Tests for neighbor finding."""

    def test_neighbor_north(self) -> None:
        """Neighbor to the North of origin."""
        origin = HexCoord(0, 0, 0)
        assert neighbor(origin, Direction.N) == HexCoord(0, -1, 1)

    def test_neighbor_south(self) -> None:
        """Neighbor to the South of origin."""
        origin = HexCoord(0, 0, 0)
        assert neighbor(origin, Direction.S) == HexCoord(0, 1, -1)

    def test_all_six_neighbors_from_origin(self) -> None:
        """All 6 neighbors from origin are correct."""
        origin = HexCoord(0, 0, 0)
        expected = [
            HexCoord(0, -1, 1),  # N
            HexCoord(1, -1, 0),  # NE
            HexCoord(1, 0, -1),  # SE
            HexCoord(0, 1, -1),  # S
            HexCoord(-1, 1, 0),  # SW
            HexCoord(-1, 0, 1),  # NW
        ]
        for direction in Direction:
            assert neighbor(origin, direction) == expected[direction]

    def test_opposite_directions_return_original(self) -> None:
        """Moving in opposite directions returns to original."""
        coord = HexCoord(5, -3, -2)
        for direction in Direction:
            there = neighbor(coord, direction)
            assert neighbor(there, opposite(direction)) == coord

    def test_invalid_direction_type(self) -> None:
        """Non-Direction type raises ValueError."""
        origin = HexCoord(0, 0, 0)
        with pytest.raises(ValueError, match="must be a Direction enum"):
            neighbor(origin, 0)  # type: ignore[arg-type]

    def test_direction_enum_values(self) -> None:
        """All Direction enum values work correctly."""
        origin = HexCoord(0, 0, 0)
        for direction in Direction:
            result = neighbor(origin, direction)
            assert isinstance(result, HexCoord)
            # Neighbor should be exactly 1 step away
            assert distance(origin, result) == 1


class TestAllNeighbors:
    """Tests for all_neighbors function."""

    def test_all_neighbors_count(self) -> None:
        """all_neighbors returns exactly 6 neighbors."""
        origin = HexCoord(0, 0, 0)
        neighbors = all_neighbors(origin)
        assert len(neighbors) == 6

    def test_all_neighbors_are_adjacent(self) -> None:
        """All returned neighbors are exactly 1 step away."""
        coord = HexCoord(3, -1, -2)
        for n in all_neighbors(coord):
            assert distance(coord, n) == 1

    def test_all_neighbors_are_unique(self) -> None:
        """All 6 neighbors are distinct coordinates."""
        origin = HexCoord(0, 0, 0)
        neighbors = all_neighbors(origin)
        assert len(set(neighbors)) == 6

    def test_all_neighbors_clockwise_order(self) -> None:
        """Neighbors are returned in clockwise order from North."""
        origin = HexCoord(0, 0, 0)
        neighbors = all_neighbors(origin)
        expected_order = [
            HexCoord(0, -1, 1),  # N
            HexCoord(1, -1, 0),  # NE
            HexCoord(1, 0, -1),  # SE
            HexCoord(0, 1, -1),  # S
            HexCoord(-1, 1, 0),  # SW
            HexCoord(-1, 0, 1),  # NW
        ]
        assert neighbors == expected_order


class TestArithmetic:
    """Tests for coordinate arithmetic functions."""

    def test_add_basic(self) -> None:
        """Basic addition of coordinates."""
        a = HexCoord(1, -1, 0)
        b = HexCoord(1, 0, -1)
        result = add(a, b)
        assert result == HexCoord(2, -1, -1)

    def test_add_preserves_invariant(self) -> None:
        """Addition preserves q + r + s = 0 invariant."""
        a = HexCoord(3, -5, 2)
        b = HexCoord(-2, 4, -2)
        result = add(a, b)
        assert result.q + result.r + result.s == 0

    def test_subtract_basic(self) -> None:
        """Basic subtraction of coordinates."""
        a = HexCoord(2, -1, -1)
        b = HexCoord(1, 0, -1)
        result = subtract(a, b)
        assert result == HexCoord(1, -1, 0)

    def test_subtract_preserves_invariant(self) -> None:
        """Subtraction preserves q + r + s = 0 invariant."""
        a = HexCoord(3, -5, 2)
        b = HexCoord(-2, 4, -2)
        result = subtract(a, b)
        assert result.q + result.r + result.s == 0

    def test_scale_basic(self) -> None:
        """Basic scaling of coordinate."""
        coord = HexCoord(1, -1, 0)
        result = scale(coord, 3)
        assert result == HexCoord(3, -3, 0)

    def test_scale_preserves_invariant(self) -> None:
        """Scaling preserves q + r + s = 0 invariant."""
        coord = HexCoord(2, -3, 1)
        result = scale(coord, 5)
        assert result.q + result.r + result.s == 0

    def test_scale_by_zero(self) -> None:
        """Scaling by zero returns origin."""
        coord = HexCoord(5, -3, -2)
        result = scale(coord, 0)
        assert result == HexCoord(0, 0, 0)

    def test_scale_by_negative(self) -> None:
        """Scaling by negative value inverts direction."""
        coord = HexCoord(1, -1, 0)
        result = scale(coord, -1)
        assert result == HexCoord(-1, 1, 0)

    def test_identity_add_subtract(self) -> None:
        """add(a, subtract(b, b)) = a (identity property)."""
        a = HexCoord(5, -3, -2)
        b = HexCoord(2, -1, -1)
        zero = subtract(b, b)
        assert zero == HexCoord(0, 0, 0)
        assert add(a, zero) == a

    @given(
        integers(min_value=-100, max_value=100),
        integers(min_value=-100, max_value=100),
        integers(min_value=-100, max_value=100),
        integers(min_value=-100, max_value=100),
    )
    def test_add_subtract_inverse(self, q1: int, r1: int, q2: int, r2: int) -> None:
        """Subtraction is the inverse of addition."""
        a = HexCoord(q1, r1, -q1 - r1)
        b = HexCoord(q2, r2, -q2 - r2)
        assert subtract(add(a, b), b) == a


class TestInRange:
    """Tests for in_range function."""

    def test_range_zero(self) -> None:
        """Range 0 returns only the center."""
        center = HexCoord(0, 0, 0)
        result = in_range(center, 0)
        assert result == [center]

    def test_range_one_count(self) -> None:
        """Range 1 returns center + 6 neighbors = 7 tiles."""
        center = HexCoord(0, 0, 0)
        result = in_range(center, 1)
        assert len(result) == 7

    def test_range_two_count(self) -> None:
        """Range 2 returns 19 tiles."""
        center = HexCoord(0, 0, 0)
        result = in_range(center, 2)
        assert len(result) == 19

    def test_range_three_count(self) -> None:
        """Range 3 returns 37 tiles (1 + 6 + 12 + 18)."""
        center = HexCoord(0, 0, 0)
        result = in_range(center, 3)
        assert len(result) == 37

    def test_range_spiral_order_center_first(self) -> None:
        """Spiral order: center is first."""
        center = HexCoord(5, -3, -2)
        result = in_range(center, 2)
        assert result[0] == center

    def test_range_spiral_order_ring_one(self) -> None:
        """Spiral order: ring 1 follows center in clockwise order from N."""
        center = HexCoord(0, 0, 0)
        result = in_range(center, 1)
        # After center, ring 1 should be N, NE, SE, S, SW, NW
        expected_ring1 = [
            HexCoord(0, -1, 1),  # N
            HexCoord(1, -1, 0),  # NE
            HexCoord(1, 0, -1),  # SE
            HexCoord(0, 1, -1),  # S
            HexCoord(-1, 1, 0),  # SW
            HexCoord(-1, 0, 1),  # NW
        ]
        assert result[1:7] == expected_ring1

    def test_range_all_within_distance(self) -> None:
        """All returned coordinates are within the specified radius."""
        center = HexCoord(3, -1, -2)
        radius = 4
        result = in_range(center, radius)
        for coord in result:
            assert distance(center, coord) <= radius

    def test_range_negative_raises(self) -> None:
        """Negative radius raises ValueError."""
        center = HexCoord(0, 0, 0)
        with pytest.raises(ValueError, match="non-negative"):
            in_range(center, -1)

    def test_range_no_duplicates(self) -> None:
        """No duplicate coordinates in result."""
        center = HexCoord(0, 0, 0)
        result = in_range(center, 3)
        assert len(result) == len(set(result))


class TestDirectionVectors:
    """Tests for DIRECTION_VECTORS constant."""

    def test_direction_vectors_count(self) -> None:
        """There are exactly 6 direction vectors."""
        assert len(DIRECTION_VECTORS) == 6

    def test_direction_vectors_valid(self) -> None:
        """All direction vectors satisfy cube coordinate invariant."""
        for vec in DIRECTION_VECTORS:
            assert vec.q + vec.r + vec.s == 0

    def test_direction_vectors_unit_length(self) -> None:
        """All direction vectors have distance 1 from origin."""
        origin = HexCoord(0, 0, 0)
        for vec in DIRECTION_VECTORS:
            assert distance(origin, vec) == 1

    def test_direction_vectors_indexed_by_enum(self) -> None:
        """Direction enum values correctly index DIRECTION_VECTORS."""
        assert DIRECTION_VECTORS[Direction.N] == HexCoord(0, -1, 1)
        assert DIRECTION_VECTORS[Direction.S] == HexCoord(0, 1, -1)


class TestDirections:
    """Tests for flat-top Direction names and opposite()."""

    def test_names_clockwise_from_north(self) -> None:
        """Direction order is N, NE, SE, S, SW, NW."""
        assert [d.name for d in Direction] == ["N", "NE", "SE", "S", "SW", "NW"]

    def test_opposite_pairs(self) -> None:
        """Opposite directions pair up N/S, NE/SW, SE/NW."""
        assert opposite(Direction.N) == Direction.S
        assert opposite(Direction.NE) == Direction.SW
        assert opposite(Direction.SE) == Direction.NW
        for direction in Direction:
            assert opposite(opposite(direction)) == direction

    def test_opposite_vectors_cancel(self) -> None:
        """A direction vector plus its opposite is zero."""
        for direction in Direction:
            total = add(
                DIRECTION_VECTORS[direction], DIRECTION_VECTORS[opposite(direction)]
            )
            assert total == HexCoord(0, 0, 0)
