"""
Political queries: who holds a tile, and which districts it is in, on day N
(ADR-008 §1, as amended by DD-005).

The ``polity`` layer gives each tile the most specific polity known for it:
usually a province, sometimes a land with no known subdivisions, or a zone.
Higher levels come from following membership links upward on the same day.
"""

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.district import District
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.layer import Layer
from saskan_grid.domain.models.polity import Polity, PolityCatalog, PolityLevel
from saskan_grid.domain.models.registry import NONE, LayerValue
from saskan_grid.domain.models.time import Day
from saskan_grid.domain.services.timeline import record_on_day

POLITY_LAYER = "polity"
DISTRICTS_LAYER = "districts"

# Larger numbers are higher in the hierarchy. A zone ranks with a land, so no
# lookup climbs from one to the other.
_RANK = {
    PolityLevel.PROVINCE: 0,
    PolityLevel.REGION: 1,
    PolityLevel.LAND: 2,
    PolityLevel.ZONE: 2,
}


def value_on_day(layer: Layer, tile: HexCoord, day: Day) -> LayerValue | None:
    """Return the tile's value in the layer on the day, or None if it has none."""
    record = record_on_day(layer, tile, day)
    return None if record is None else record.value


def name_on_day(entry: Polity | District, day: Day) -> str | None:
    """Return the entry's name tag on the day, or None if it has none then."""
    for record in entry.names:
        if record.validity.contains(day):
            return record.name
    return None


def parents_on_day(catalog: PolityCatalog, polity_id: str, day: Day) -> tuple[str, ...]:
    """Return the sorted ids of the polities polity_id is a member of on the day."""
    return tuple(
        sorted(
            link.parent
            for link in catalog.parents_of(polity_id)
            if link.validity.contains(day)
        )
    )


def within(catalog: PolityCatalog, polity_id: str, ancestor_id: str) -> bool:
    """
    Return True if a chain of memberships leads from polity_id up to
    ancestor_id (DD-019 D2). Membership dates are ignored; a polity is not
    within itself.
    """
    frontier = [link.parent for link in catalog.parents_of(polity_id)]
    seen: set[str] = set()
    while frontier:
        parent = frontier.pop()
        if parent == ancestor_id:
            return True
        if parent not in seen:
            seen.add(parent)
            frontier.extend(link.parent for link in catalog.parents_of(parent))
    return False


def polity_at(
    dataset: Dataset, tile: HexCoord, level: PolityLevel, day: Day
) -> tuple[str, ...] | None:
    """
    Return the polities at the given level that hold the tile on the day.

    Returns:
        None if the tile has no ``polity`` record that day; ``()`` if the tile
        is known unclaimed or nothing at that level holds it; otherwise the
        sorted polity ids, usually one.
    """
    layer = dataset.layers.get(POLITY_LAYER)
    value = None if layer is None else value_on_day(layer, tile, day)
    if value is None:
        return None
    if value == NONE:
        return ()
    catalog = dataset.polities
    found: set[str] = set()
    frontier = [str(value)]
    seen: set[str] = set()
    while frontier:
        polity_id = frontier.pop()
        if polity_id in seen:
            continue
        seen.add(polity_id)
        polity_level = catalog.polities[polity_id].level
        if polity_level == level:
            found.add(polity_id)
        elif _RANK[polity_level] < _RANK[level]:
            frontier.extend(parents_on_day(catalog, polity_id, day))
    return tuple(sorted(found))


def districts_at(dataset: Dataset, tile: HexCoord, day: Day) -> tuple[str, ...]:
    """Return the sorted ids of the districts the tile is in on the day."""
    layer = dataset.layers.get(DISTRICTS_LAYER)
    value = None if layer is None else value_on_day(layer, tile, day)
    if not isinstance(value, tuple):
        return ()
    return tuple(sorted(value))
