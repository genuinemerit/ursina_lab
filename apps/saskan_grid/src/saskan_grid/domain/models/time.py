"""
Time in map data (ADR-005 §6).

Time is a whole number of days from the game world's zero date. A record is
valid from ``valid_from`` (inclusive) to ``valid_to`` (exclusive); a missing
bound means unbounded in that direction.
"""

from dataclasses import dataclass

Day = int


def _check_day(name: str, value: object) -> None:
    if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
        raise ValueError(f"{name} must be a whole number of days, got {value!r}")


@dataclass(frozen=True, slots=True)
class Validity:
    """
    The days on which a record holds: ``valid_from <= day < valid_to``.

    Raises:
        ValueError: If a bound is not an int, or valid_from >= valid_to.
    """

    valid_from: Day | None = None
    valid_to: Day | None = None

    def __post_init__(self) -> None:
        """Validate the bounds."""
        _check_day("valid_from", self.valid_from)
        _check_day("valid_to", self.valid_to)
        if (
            self.valid_from is not None
            and self.valid_to is not None
            and self.valid_from >= self.valid_to
        ):
            raise ValueError(
                f"valid_from ({self.valid_from}) must be before "
                f"valid_to ({self.valid_to})"
            )

    def contains(self, day: Day) -> bool:
        """Return True if the record holds on the given day."""
        after_start = self.valid_from is None or self.valid_from <= day
        before_end = self.valid_to is None or day < self.valid_to
        return after_start and before_end

    def overlaps(self, other: "Validity") -> bool:
        """Return True if some day lies in both intervals."""
        starts = [d for d in (self.valid_from, other.valid_from) if d is not None]
        ends = [d for d in (self.valid_to, other.valid_to) if d is not None]
        if not starts or not ends:
            return True
        return max(starts) < min(ends)

    def within(self, other: "Validity") -> bool:
        """Return True if every day of this interval is also in the other."""
        starts_ok = other.valid_from is None or (
            self.valid_from is not None and self.valid_from >= other.valid_from
        )
        ends_ok = other.valid_to is None or (
            self.valid_to is not None and self.valid_to <= other.valid_to
        )
        return starts_ok and ends_ok

    def __str__(self) -> str:
        """Show the interval as [from, to), with blanks for unbounded."""
        start = "" if self.valid_from is None else str(self.valid_from)
        end = "" if self.valid_to is None else str(self.valid_to)
        return f"[{start}, {end})"


ALWAYS = Validity()
