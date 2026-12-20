"""
Layers: one property's values over one grid level, over time (ADR-005 §1, §6).

A layer is a list of records. Each record gives one value to a set of tiles
for an interval of days, and names its source (ADR-007 §3). A tile may have
several records in a layer, but never two that hold on the same day.
"""

from dataclasses import dataclass

from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.registry import LayerDef, LayerValue
from saskan_grid.domain.models.tag import tag
from saskan_grid.domain.models.time import ALWAYS, Validity


@dataclass(frozen=True, slots=True)
class LayerRecord:
    """
    One value for some tiles over an interval of days.

    Raises:
        ValueError: If tiles is empty or lists a tile twice, or source is
            not a tag.
    """

    tiles: tuple[HexCoord, ...]
    value: LayerValue
    source: str
    validity: Validity = ALWAYS

    def __post_init__(self) -> None:
        """Validate tiles and source."""
        if not self.tiles:
            raise ValueError("a record needs at least one tile")
        seen: set[HexCoord] = set()
        for tile in self.tiles:
            if tile in seen:
                raise ValueError(f"tile [{tile.q}, {tile.r}] is listed twice")
            seen.add(tile)
        tag(self.source)


@dataclass(frozen=True, slots=True)
class Layer:
    """
    All records of one layer at one grid level.

    Records are numbered from 1 in error messages, in file order.

    Raises:
        ValueError: If a value is invalid for the definition, or two records
            for the same tile overlap in time.
    """

    definition: LayerDef
    grid: str
    records: tuple[LayerRecord, ...]

    def __post_init__(self) -> None:
        """Check values and overlaps."""
        name = self.definition.name
        seen: dict[HexCoord, list[int]] = {}
        for index, record in enumerate(self.records):
            try:
                self.definition.check_value(record.value)
            except ValueError as exc:
                raise ValueError(f"record {index + 1}: {exc}") from exc
            for tile in record.tiles:
                for earlier in seen.setdefault(tile, []):
                    other = self.records[earlier]
                    if record.validity.overlaps(other.validity):
                        raise ValueError(
                            f"record {index + 1}: layer {name}: "
                            f"tile [{tile.q}, {tile.r}] "
                            f"{record.validity} overlaps record {earlier + 1} "
                            f"{other.validity}"
                        )
                seen[tile].append(index)
