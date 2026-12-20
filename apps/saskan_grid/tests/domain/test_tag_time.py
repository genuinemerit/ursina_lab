"""Tests for i18n tags and time validity."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from saskan_grid.domain.models import ALWAYS, Validity, is_tag_segment, tag

bounds = st.one_of(st.none(), st.integers(min_value=-1000, max_value=1000))


class TestTag:
    """Tag format."""

    @pytest.mark.parametrize(
        "text", ["landform.hills", "settlement.byenung.name", "source.map_v1"]
    )
    def test_valid(self, text: str) -> None:
        """Dotted lowercase segments are tags."""
        assert tag(text) == text

    @pytest.mark.parametrize(
        "text",
        ["hills", "Landform.hills", "landform..hills", "landform.2nd", "a.b-c", "", 5],
    )
    def test_invalid(self, text: object) -> None:
        """Single segments, capitals, empty segments and non-strings are rejected."""
        with pytest.raises(ValueError, match="not a tag"):
            tag(text)

    def test_segment(self) -> None:
        """A segment is one lowercase word."""
        assert is_tag_segment("water_fraction")
        assert not is_tag_segment("landform.hills")
        assert not is_tag_segment("1st")
        assert not is_tag_segment(None)


class TestValidity:
    """Validity intervals: from inclusive, to exclusive."""

    def test_contains(self) -> None:
        """valid_from is inclusive and valid_to exclusive."""
        validity = Validity(10, 20)
        assert not validity.contains(9)
        assert validity.contains(10)
        assert validity.contains(19)
        assert not validity.contains(20)

    def test_unbounded(self) -> None:
        """Missing bounds are unbounded."""
        assert ALWAYS.contains(-(10**9))
        assert Validity(valid_to=5).contains(-100)
        assert Validity(valid_from=5).contains(10**9)

    @pytest.mark.parametrize("bounds_", [(5, 5), (6, 5)])
    def test_rejects_empty_interval(self, bounds_: tuple[int, int]) -> None:
        """valid_from must be before valid_to."""
        with pytest.raises(ValueError, match="before"):
            Validity(*bounds_)

    @pytest.mark.parametrize("value", [1.5, True, "1"])
    def test_rejects_non_int(self, value: object) -> None:
        """Days are whole numbers."""
        with pytest.raises(ValueError, match="whole number"):
            Validity(value)  # type: ignore[arg-type]

    def test_overlaps(self) -> None:
        """Touching intervals do not overlap; shared days do."""
        assert not Validity(0, 10).overlaps(Validity(10, 20))
        assert Validity(0, 11).overlaps(Validity(10, 20))
        assert Validity(valid_to=10).overlaps(ALWAYS)
        assert not Validity(valid_to=10).overlaps(Validity(valid_from=10))

    @pytest.mark.parametrize(
        ("inner", "outer", "expected"),
        [
            (Validity(10, 20), Validity(10, 20), True),
            (Validity(12, 18), Validity(10, 20), True),
            (Validity(5, 15), Validity(10, 20), False),
            (Validity(15, 25), Validity(10, 20), False),
            (Validity(10, 20), ALWAYS, True),
            (ALWAYS, ALWAYS, True),
            (Validity(valid_from=10), Validity(10, 20), False),
            (Validity(valid_to=20), Validity(10, 20), False),
            (Validity(valid_from=15), Validity(valid_from=10), True),
            (Validity(valid_to=15), Validity(valid_to=20), True),
        ],
    )
    def test_within(self, inner: Validity, outer: Validity, expected: bool) -> None:
        """An interval is within another if it holds on no extra day."""
        assert inner.within(outer) is expected

    @given(bounds, bounds, bounds, bounds, st.integers(-1100, 1100))
    def test_overlaps_matches_days(
        self,
        a_from: int | None,
        a_to: int | None,
        b_from: int | None,
        b_to: int | None,
        day: int,
    ) -> None:
        """A day in both intervals means they overlap, and overlap is symmetric."""
        if a_from is not None and a_to is not None and a_from >= a_to:
            return
        if b_from is not None and b_to is not None and b_from >= b_to:
            return
        a, b = Validity(a_from, a_to), Validity(b_from, b_to)
        assert a.overlaps(b) == b.overlaps(a)
        if a.contains(day) and b.contains(day):
            assert a.overlaps(b)

    def test_str(self) -> None:
        """Intervals print with the field names used in data files."""
        assert str(Validity(1, 5)) == "(valid_from 1, valid_to 5)"
        assert str(Validity(1)) == "(valid_from 1)"
        assert str(Validity(None, 5)) == "(valid_to 5)"
        assert str(ALWAYS) == "(always)"
