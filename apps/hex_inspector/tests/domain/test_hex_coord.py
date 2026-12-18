"""Tests for HexCoord class."""

import pytest
from hypothesis import given
from hypothesis.strategies import integers

from hex_inspector.domain.models import HexCoord


class TestHexCoordCreation:
    """Tests for HexCoord creation and validation."""

    def test_valid_origin(self) -> None:
        """Origin (0, 0, 0) is a valid coordinate."""
        coord = HexCoord(0, 0, 0)
        assert coord.q == 0
        assert coord.r == 0
        assert coord.s == 0

    def test_valid_positive_negative(self) -> None:
        """Coordinates with positive and negative values summing to zero."""
        coord = HexCoord(3, -1, -2)
        assert coord.q == 3
        assert coord.r == -1
        assert coord.s == -2

    def test_valid_all_negative_positive(self) -> None:
        """Another valid coordinate combination."""
        coord = HexCoord(-5, 2, 3)
        assert coord.q == -5
        assert coord.r == 2
        assert coord.s == 3

    def test_invalid_sum_positive(self) -> None:
        """Coordinates summing to positive value raise ValueError."""
        with pytest.raises(ValueError, match="q \\+ r \\+ s = 0"):
            HexCoord(1, 1, 1)

    def test_invalid_sum_negative(self) -> None:
        """Coordinates summing to negative value raise ValueError."""
        with pytest.raises(ValueError, match="q \\+ r \\+ s = 0"):
            HexCoord(-1, -1, -1)

    def test_invalid_off_by_one(self) -> None:
        """Coordinates off by one raise ValueError."""
        with pytest.raises(ValueError, match="sum=1"):
            HexCoord(1, 0, 0)

    @given(
        integers(min_value=-1000, max_value=1000),
        integers(min_value=-1000, max_value=1000),
    )
    def test_invariant_preserved_hypothesis(self, q: int, r: int) -> None:
        """Property-based test: any q, r with s = -q - r is valid."""
        s = -q - r
        coord = HexCoord(q, r, s)
        assert coord.q + coord.r + coord.s == 0


class TestHexCoordEquality:
    """Tests for HexCoord equality and hashing."""

    def test_equal_coordinates(self) -> None:
        """Equal coordinates compare equal."""
        coord1 = HexCoord(1, -1, 0)
        coord2 = HexCoord(1, -1, 0)
        assert coord1 == coord2

    def test_different_coordinates(self) -> None:
        """Different coordinates compare unequal."""
        coord1 = HexCoord(1, -1, 0)
        coord2 = HexCoord(2, -1, -1)
        assert coord1 != coord2

    def test_hash_consistency(self) -> None:
        """Equal coordinates have equal hashes."""
        coord1 = HexCoord(1, -1, 0)
        coord2 = HexCoord(1, -1, 0)
        assert hash(coord1) == hash(coord2)

    def test_usable_in_set(self) -> None:
        """HexCoord can be used in sets."""
        coords = {HexCoord(0, 0, 0), HexCoord(1, -1, 0), HexCoord(0, 0, 0)}
        assert len(coords) == 2

    def test_usable_as_dict_key(self) -> None:
        """HexCoord can be used as dictionary key."""
        mapping = {HexCoord(0, 0, 0): "origin", HexCoord(1, -1, 0): "northeast"}
        assert mapping[HexCoord(0, 0, 0)] == "origin"
        assert mapping[HexCoord(1, -1, 0)] == "northeast"


class TestHexCoordRepr:
    """Tests for HexCoord string representation."""

    def test_repr_origin(self) -> None:
        """Origin repr is clear and complete."""
        coord = HexCoord(0, 0, 0)
        assert repr(coord) == "HexCoord(0, 0, 0)"

    def test_repr_positive_negative(self) -> None:
        """Repr shows all three coordinates clearly."""
        coord = HexCoord(3, -1, -2)
        assert repr(coord) == "HexCoord(3, -1, -2)"

    def test_repr_large_values(self) -> None:
        """Repr handles large values."""
        coord = HexCoord(1000, -500, -500)
        assert repr(coord) == "HexCoord(1000, -500, -500)"


class TestHexCoordImmutability:
    """Tests for HexCoord immutability."""

    def test_frozen_dataclass(self) -> None:
        """HexCoord is immutable (frozen dataclass)."""
        coord = HexCoord(1, -1, 0)
        with pytest.raises(AttributeError):
            coord.q = 2  # type: ignore[misc]
