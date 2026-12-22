"""
Derived polity borders and claimed tiles on day N (ADR-008 §1, DD-007).

Borders are never stored. An edge between two tiles carries a border at the
first level at which their resolved polities differ: land, then zone, then
region, then province (DD-017). A land beside a zone is a land border; zone
lines part zones from each other and from unclaimed tiles. A border is loose
if a polity on either side at its level is loose; for a land border, a zone on
either side counts too. Only edges between two tiles that both have a
``polity`` value (``"none"`` included) can carry one; coasts, open sea and
unmapped land are geography.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.places import Edge
from saskan_grid.domain.models.polity import Boundary, PolityLevel
from saskan_grid.domain.models.time import Day
from saskan_grid.domain.services.places import edge_tiles, tile_edges
from saskan_grid.domain.services.politics import polity_at, value_on_day

CLAIMS_LAYER = "claims"

# Levels in the order checked: the first that differs sets the border.
LEVELS_DOWN = (
    PolityLevel.LAND,
    PolityLevel.ZONE,
    PolityLevel.REGION,
    PolityLevel.PROVINCE,
)

_ZONE = LEVELS_DOWN.index(PolityLevel.ZONE)

# A tile's resolved polities: one set of ids per level, in LEVELS_DOWN order.
_Resolved = tuple[frozenset[str], ...]


@dataclass(frozen=True, slots=True)
class Border:
    """
    The border on one edge.

    Attributes:
        level: The first level, in LEVELS_DOWN order, at which the sides differ.
        loose: True if a polity on either side at that level is loose.
    """

    level: PolityLevel
    loose: bool


def _resolve(dataset: Dataset, tile: HexCoord, day: Day) -> _Resolved | None:
    """Return the tile's polities at each level, or None if it has no record."""
    found = [polity_at(dataset, tile, level, day) for level in LEVELS_DOWN]
    if found[0] is None:
        return None
    return tuple(frozenset(ids or ()) for ids in found)


def borders_on_day(
    dataset: Dataset, tiles: Iterable[HexCoord], day: Day
) -> dict[Edge, Border]:
    """
    Return the border on every edge between two of the tiles, on the day.

    Edges with no border, or with a tile outside ``tiles`` or without a
    ``polity`` record, are absent.
    """
    tile_set = set(tiles)
    resolved = {tile: _resolve(dataset, tile, day) for tile in tile_set}
    borders: dict[Edge, Border] = {}
    for tile in tile_set:
        for edge in tile_edges(tile):
            if edge in borders:
                continue
            first, second = edge_tiles(edge)
            if first not in tile_set or second not in tile_set:
                continue
            border = _border(dataset, resolved[first], resolved[second])
            if border is not None:
                borders[edge] = border
    return borders


def _border(
    dataset: Dataset, first: _Resolved | None, second: _Resolved | None
) -> Border | None:
    if first is None or second is None:
        return None
    for level, ours, theirs in zip(LEVELS_DOWN, first, second):
        if ours != theirs:
            sides = ours | theirs
            if level is PolityLevel.LAND:  # a zone beside a land softens it too
                sides |= first[_ZONE] | second[_ZONE]
            polities = dataset.polities.polities
            loose = any(
                polities[polity_id].boundary is Boundary.LOOSE for polity_id in sides
            )
            return Border(level, loose)
    return None


def claimed_on_day(
    dataset: Dataset, tiles: Iterable[HexCoord], day: Day
) -> tuple[HexCoord, ...]:
    """Return the tiles, in the order given, with a non-empty claims value."""
    layer = dataset.layers.get(CLAIMS_LAYER)
    if layer is None:
        return ()
    return tuple(tile for tile in tiles if value_on_day(layer, tile, day))
