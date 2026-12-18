"""
Catalogs of named entities (ADR-005 §1). So far only sources (ADR-007 §3).
"""

import datetime
from dataclasses import dataclass

from saskan_grid.domain.models.tag import tag


@dataclass(frozen=True, slots=True)
class Source:
    """
    Where map data came from: a survey, an import, or hand entry.

    Attributes:
        id: Catalog id, a tag such as ``source.inkarnate_map_v1``.
        name: Name tag.
        date: Real-world date of the source.
        notes: Free-text author notes; never displayed.

    Raises:
        ValueError: If id or name is not a tag.
    """

    id: str
    name: str
    date: datetime.date
    notes: str = ""

    def __post_init__(self) -> None:
        """Validate the tags."""
        tag(self.id)
        tag(self.name)
