"""
Names over time (ADR-005 §5, §6).

Catalog entries such as polities and districts carry one or more name tags,
each valid for an interval of days. Names never overlap, so an entry has at
most one name on any day.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from saskan_grid.domain.models.tag import tag
from saskan_grid.domain.models.time import ALWAYS, Validity


@dataclass(frozen=True, slots=True)
class NameRecord:
    """
    One name tag and the days it is used.

    Raises:
        ValueError: If name is not a tag.
    """

    name: str
    validity: Validity = ALWAYS

    def __post_init__(self) -> None:
        """Validate the tag."""
        tag(self.name)


def check_names(names: Sequence[NameRecord]) -> None:
    """
    Check that there is at least one name and no two overlap in time.

    Names are numbered from 1 in error messages.

    Raises:
        ValueError: If names is empty or two names overlap.
    """
    if not names:
        raise ValueError("at least one name is needed")
    for index, record in enumerate(names):
        for earlier in range(index):
            other = names[earlier]
            if record.validity.overlaps(other.validity):
                raise ValueError(
                    f"name {index + 1} {record.validity} overlaps "
                    f"name {earlier + 1} {other.validity}"
                )
