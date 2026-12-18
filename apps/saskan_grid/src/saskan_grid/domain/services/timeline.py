"""
The map on day N (ADR-005 §6).

A layer's value for a tile on day N comes from the record whose validity
contains N. Records never overlap for a tile, so there is at most one.
"""

from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.layer import Layer
from saskan_grid.domain.models.registry import LayerValue
from saskan_grid.domain.models.time import Day


def layer_on_day(layer: Layer, day: Day) -> dict[HexCoord, LayerValue]:
    """
    Return each tile's value in the layer on the given day.

    Tiles with no record holding that day are absent from the result.
    """
    values: dict[HexCoord, LayerValue] = {}
    for record in layer.records:
        if record.validity.contains(day):
            for tile in record.tiles:
                values[tile] = record.value
    return values
