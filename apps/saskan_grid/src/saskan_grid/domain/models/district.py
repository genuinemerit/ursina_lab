"""
Districts (DD-005 D4, D5).

A district is a named area that people recognize but that sits outside the
polity hierarchy: a town's hinterland, a historical or cultural area, official
or not. Districts may overlap each other and cross polity borders.
"""

from dataclasses import dataclass

from saskan_grid.domain.models.names import NameRecord, check_names
from saskan_grid.domain.models.polity import Boundary
from saskan_grid.domain.models.tag import tag
from saskan_grid.domain.models.time import ALWAYS, Validity

DISTRICT_PREFIX = "district"


@dataclass(frozen=True, slots=True)
class District:
    """
    One named area.

    Attributes:
        id: Catalog id, starting ``district.``.
        names: Name tags over time, not overlapping.
        kind: A free tag such as ``district_kind.hinterland``.
        official: Whether the area has official status.
        boundary: Firm or loose.
        validity: The days the district exists.

    Raises:
        ValueError: If a tag is invalid, the id lacks the ``district.``
            prefix, or the names are empty or overlap.
    """

    id: str
    names: tuple[NameRecord, ...]
    kind: str
    official: bool
    boundary: Boundary
    validity: Validity = ALWAYS

    def __post_init__(self) -> None:
        """Validate id, kind and names."""
        tag(self.id)
        if self.id.split(".")[0] != DISTRICT_PREFIX:
            raise ValueError(
                f"district {self.id}: id must start with {DISTRICT_PREFIX!r}"
            )
        tag(self.kind)
        try:
            check_names(self.names)
        except ValueError as exc:
            raise ValueError(f"district {self.id}: {exc}") from exc
