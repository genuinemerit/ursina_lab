"""
Grid levels: parents, children and patches (ADR-006 §3, §5; DD-014).

Levels share the world frame, so a hex's **parent** is the hex of the coarser
level that contains its centre, and a parent's **children** are every finer
hex whose parent it is. With a whole-number size ratio k, the child at
(k·q, k·r) sits on the parent's centre.

A **patch** is the children of one parent tile, as a dataset at the child
level. Its values are derived from the parent tile's records (D3, D4):
totals (``sum`` layers) are split by area, everything else is inherited.
"""

import math
from enum import StrEnum

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.layer import Layer, LayerRecord
from saskan_grid.domain.models.registry import Aggregate, LayerDef, LayerValue
from saskan_grid.domain.services.hex_math import in_range, scale
from saskan_grid.domain.services.layout import hex_to_world, world_to_hex


class Refine(StrEnum):
    """How a parent's value is handed to its children (D3)."""

    INHERIT = "inherit"
    SPLIT = "split"


def ratio(parent_spec: GridSpec, child_spec: GridSpec) -> int:
    """
    Return k, how many child hexes fit across one parent hex.

    Raises:
        ValueError: If the sizes are not a whole-number ratio of 2 or more.

    Example:
        >>> ratio(GridSpec("L0", 40.0), GridSpec("L1", 2.0))
        20
    """
    exact = parent_spec.across_flats_km / child_spec.across_flats_km
    k = round(exact)
    if k < 2 or not math.isclose(exact, k, rel_tol=1e-9):
        raise ValueError(
            f"{parent_spec.level} ({parent_spec.across_flats_km} km) is not a whole "
            f"multiple of {child_spec.level} ({child_spec.across_flats_km} km)"
        )
    return k


def parent_of(child: HexCoord, child_spec: GridSpec, parent_spec: GridSpec) -> HexCoord:
    """
    Return the parent-level hex containing the child's centre.

    Example:
        >>> parent_of(HexCoord(20, -40, 20), GridSpec("L1", 2.0), GridSpec("L0", 40.0))
        HexCoord(1, -2, 1)
    """
    return world_to_hex(parent_spec, hex_to_world(child_spec, child))


def children_of(
    parent: HexCoord, parent_spec: GridSpec, child_spec: GridSpec
) -> tuple[HexCoord, ...]:
    """
    Return every child-level hex whose parent is the given hex, by q then r.

    Children of neighbouring parents never overlap and leave no gaps, since
    each child has exactly one parent. A parent has about k² children.
    """
    k = ratio(parent_spec, child_spec)
    # A parent's corner is about 0.58 k child widths from its centre, so a
    # radius of k child hexes holds every candidate.
    candidates = in_range(scale(parent, k), k)
    return tuple(
        sorted(
            (
                child
                for child in candidates
                if parent_of(child, child_spec, parent_spec) == parent
            ),
            key=lambda tile: (tile.q, tile.r),
        )
    )


def refine_rule(definition: LayerDef) -> Refine:
    """Return how a layer's values go down a level: split totals, inherit the rest."""
    return Refine.SPLIT if definition.aggregate is Aggregate.SUM else Refine.INHERIT


def refined_value(definition: LayerDef, value: LayerValue, k: int) -> LayerValue:
    """
    Return a child's value from its parent's.

    A split value is shared by area: one child hex has 1/k² of its parent's
    area. Numbers come back as floats, like loaded values.
    """
    if refine_rule(definition) is Refine.SPLIT and isinstance(value, float):
        return value / (k * k)
    return value


def patch(dataset: Dataset, parent: HexCoord, child_spec: GridSpec) -> Dataset:
    """
    Return the children of one tile as a dataset at the child level (D4).

    Catalogs, sources and underlay are shared. Each record that covers the
    parent becomes one record over all the children, with the refined value
    and the same source and days, so the patch changes on the same days as
    its parent. The extent is the box around the children's centres.
    """
    k = ratio(dataset.spec, child_spec)
    children = children_of(parent, dataset.spec, child_spec)
    centres = [hex_to_world(child_spec, child) for child in children]
    extent = Extent(
        min(point.x_km for point in centres),
        min(point.y_km for point in centres),
        max(point.x_km for point in centres),
        max(point.y_km for point in centres),
    )
    layers = {
        name: Layer(
            layer.definition,
            child_spec.level,
            tuple(
                LayerRecord(
                    children,
                    refined_value(layer.definition, record.value, k),
                    record.source,
                    record.validity,
                )
                for record in layer.records
                if parent in record.tiles
            ),
        )
        for name, layer in dataset.layers.items()
    }
    return Dataset(
        spec=child_spec,
        extent=extent,
        sources=dataset.sources,
        layers=layers,
        polities=dataset.polities,
        districts=dataset.districts,
        notes=dataset.notes,
        underlay=dataset.underlay,
    )
