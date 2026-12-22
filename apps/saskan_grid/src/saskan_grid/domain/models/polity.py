"""
Polities and their memberships (ADR-008 §1, as amended by DD-005).

A polity is a land, a region or a province, or a zone: a named area outside
the lands that is not a land itself (DD-017). Its id's first segment is its
level: ``land.saskantinon``, ``region.kahila_lands``, ``province.kahilaqor``,
``zone.cushan_wilds``. Membership links join a province to a region or a land,
and a region to a land, for an interval of days; a zone stands alone. Borders
are never stored; they are derived from the tiles each polity holds.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType

from saskan_grid.domain.models.names import NameRecord, check_names
from saskan_grid.domain.models.tag import tag
from saskan_grid.domain.models.time import ALWAYS, Validity


class PolityLevel(StrEnum):
    """Levels of the polity hierarchy, from largest to smallest, and zones."""

    LAND = "land"
    REGION = "region"
    PROVINCE = "province"
    ZONE = "zone"


class Boundary(StrEnum):
    """Whether an area's edge is well defined (firm) or vague (loose)."""

    FIRM = "firm"
    LOOSE = "loose"


# The levels a polity of each level may be a member of.
ALLOWED_PARENTS: Mapping[PolityLevel, tuple[PolityLevel, ...]] = MappingProxyType(
    {
        PolityLevel.PROVINCE: (PolityLevel.REGION, PolityLevel.LAND),
        PolityLevel.REGION: (PolityLevel.LAND,),
        PolityLevel.LAND: (),
        PolityLevel.ZONE: (),
    }
)


@dataclass(frozen=True, slots=True)
class Polity:
    """
    One land, region, province or zone.

    Attributes:
        id: Catalog id; its first segment is the level.
        level: Land, region, province or zone.
        names: Name tags over time, not overlapping.
        boundary: Firm or loose.
        title: Optional tag for the kind of polity, e.g. ``polity_title.dominion``.
        validity: The days the polity exists.

    Raises:
        ValueError: If a tag is invalid, the id's prefix is not the level, or
            the names are empty or overlap.
    """

    id: str
    level: PolityLevel
    names: tuple[NameRecord, ...]
    boundary: Boundary
    title: str | None = None
    validity: Validity = ALWAYS

    def __post_init__(self) -> None:
        """Validate id, title and names."""
        tag(self.id)
        if self.id.split(".")[0] != self.level:
            raise ValueError(
                f"polity {self.id}: id must start with its level, '{self.level}'"
            )
        if self.title is not None:
            tag(self.title)
        try:
            check_names(self.names)
        except ValueError as exc:
            raise ValueError(f"polity {self.id}: {exc}") from exc


@dataclass(frozen=True, slots=True)
class Membership:
    """
    A child polity's membership of a parent polity over an interval of days.

    Raises:
        ValueError: If child or parent is not a tag.
    """

    child: str
    parent: str
    validity: Validity = ALWAYS

    def __post_init__(self) -> None:
        """Validate the tags."""
        tag(self.child)
        tag(self.parent)


@dataclass(frozen=True, slots=True)
class PolityCatalog:
    """
    All polities, by id, and the membership links between them.

    Memberships are numbered from 1 in error messages, in order.

    Raises:
        ValueError: If a key does not match its polity, or a membership names
            an unknown polity, links to a level that is not allowed, lies
            outside either polity's validity, or overlaps another link of the
            same pair.
    """

    polities: Mapping[str, Polity] = field(default_factory=dict)
    memberships: tuple[Membership, ...] = ()

    def __post_init__(self) -> None:
        """Check keys and links, and freeze the mapping."""
        for key, polity in self.polities.items():
            if key != polity.id:
                raise ValueError(f"polity key {key!r} does not match {polity.id!r}")
        for index, link in enumerate(self.memberships):
            try:
                self._check_link(link, self.memberships[:index])
            except ValueError as exc:
                raise ValueError(f"membership {index + 1}: {exc}") from exc
        object.__setattr__(self, "polities", MappingProxyType(dict(self.polities)))

    def _check_link(self, link: Membership, earlier: tuple[Membership, ...]) -> None:
        for polity_id in (link.child, link.parent):
            if polity_id not in self.polities:
                raise ValueError(f"unknown polity {polity_id}")
        child = self.polities[link.child]
        parent = self.polities[link.parent]
        if parent.level not in ALLOWED_PARENTS[child.level]:
            raise ValueError(
                f"a {child.level} cannot be a member of a {parent.level} "
                f"({link.child} in {link.parent})"
            )
        for polity in (child, parent):
            if not link.validity.within(polity.validity):
                raise ValueError(
                    f"{link.child} in {link.parent} {link.validity} lies outside "
                    f"{polity.id} {polity.validity}"
                )
        for other_index, other in enumerate(earlier):
            if (other.child, other.parent) == (link.child, link.parent) and (
                link.validity.overlaps(other.validity)
            ):
                raise ValueError(
                    f"{link.child} in {link.parent} {link.validity} overlaps "
                    f"membership {other_index + 1} {other.validity}"
                )

    def parents_of(self, polity_id: str) -> tuple[Membership, ...]:
        """Return the membership links in which polity_id is the child."""
        return tuple(link for link in self.memberships if link.child == polity_id)
