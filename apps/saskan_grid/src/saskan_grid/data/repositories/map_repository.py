"""
Load the property registry and map datasets from TOML.

A dataset is a folder::

    <dataset>/
    ├── dataset.toml      grid level, extent, notes
    ├── sources.toml      source catalog
    └── layers/*.toml     one file per layer, named after the layer

Each file is checked against its JSON Schema, then built into domain models,
which check their own rules. Checks that span files are made here. Every
error is a ``ValueError`` naming the file and, for layer records, the record
number (from 1).
"""

import datetime
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from saskan_grid.data.repositories.toml_files import read_toml
from saskan_grid.domain.models.catalog import Source
from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.layer import Layer, LayerRecord
from saskan_grid.domain.models.registry import (
    Aggregate,
    Category,
    LayerDef,
    Registry,
    Unit,
    ValueKind,
)
from saskan_grid.domain.models.time import Validity
from saskan_grid.domain.services.layout import hex_to_world

DATASET_FILE = "dataset.toml"
SOURCES_FILE = "sources.toml"
LAYERS_DIR = "layers"


@dataclass(frozen=True, slots=True)
class _Frame:
    """What a layer's records are checked against: the dataset's grid and catalogs."""

    spec: GridSpec
    extent: Extent
    sources: dict[str, Source]


def load_registry(path: Path) -> Registry:
    """
    Load layer definitions from a registry file.

    Raises:
        ValueError: If the file is unreadable, malformed or inconsistent.
    """
    data = read_toml(path, "registry")
    layers: dict[str, LayerDef] = {}
    for name, table in data["layers"].items():
        try:
            layers[name] = _layer_def(name, table)
        except ValueError as exc:
            raise ValueError(f"{path}: [layers.{name}]: {exc}") from exc
    return Registry(layers)


def load_dataset(
    folder: Path, registry: Registry, spec_for_level: Callable[[str], GridSpec]
) -> Dataset:
    """
    Load a dataset folder.

    Args:
        folder: The dataset folder.
        registry: Layer definitions.
        spec_for_level: Returns the GridSpec for a level name, raising
            ValueError if the level is not configured.

    Raises:
        ValueError: If any file is unreadable, malformed or inconsistent.
    """
    dataset_path = folder / DATASET_FILE
    header = read_toml(dataset_path, "dataset")
    try:
        spec = spec_for_level(header["level"])
        extent = Extent(**header["extent"])
    except ValueError as exc:
        raise ValueError(f"{dataset_path}: {exc}") from exc

    sources = _load_sources(folder / SOURCES_FILE)
    layers: dict[str, Layer] = {}
    layer_dir = folder / LAYERS_DIR
    paths = sorted(layer_dir.glob("*.toml")) if layer_dir.is_dir() else []
    for path in paths:
        layer = _load_layer(path, registry, _Frame(spec, extent, sources))
        layers[layer.definition.name] = layer
    return Dataset(spec, extent, sources, layers, header.get("notes", ""))


def _layer_def(name: str, table: dict[str, Any]) -> LayerDef:
    value_range = table.get("range")
    unit = table.get("unit")
    return LayerDef(
        name=name,
        category=Category(table["category"]),
        kind=ValueKind(table["kind"]),
        aggregate=Aggregate(table["aggregate"]),
        unit=None if unit is None else Unit(unit),
        value_range=None if value_range is None else (value_range[0], value_range[1]),
        values=tuple(table.get("values", ())),
    )


def _load_sources(path: Path) -> dict[str, Source]:
    data = read_toml(path, "sources")
    sources: dict[str, Source] = {}
    for index, entry in enumerate(data["sources"], start=1):
        where = f"{path}: source {index}"
        if entry["id"] in sources:
            raise ValueError(f"{where}: duplicate id {entry['id']}")
        try:
            sources[entry["id"]] = Source(
                id=entry["id"],
                name=entry["name"],
                date=datetime.date.fromisoformat(entry["date"]),
                notes=entry.get("notes", ""),
            )
        except ValueError as exc:
            raise ValueError(f"{where}: {exc}") from exc
    return sources


def _load_layer(path: Path, registry: Registry, frame: _Frame) -> Layer:
    data = read_toml(path, "layer")
    name = data["layer"]
    if name != path.stem:
        raise ValueError(f"{path}: layer {name!r} must be in a file named {name}.toml")
    if name not in registry.layers:
        raise ValueError(f"{path}: layer {name!r} is not in the registry")
    if data["grid"] != frame.spec.level:
        raise ValueError(
            f"{path}: grid {data['grid']!r} does not match the dataset level "
            f"{frame.spec.level!r}"
        )
    definition = registry.layers[name]
    records = []
    for index, entry in enumerate(data["records"], start=1):
        try:
            records.append(_record(entry, data.get("source"), definition, frame))
        except ValueError as exc:
            raise ValueError(f"{path}: record {index}: {exc}") from exc
    try:
        return Layer(definition, frame.spec.level, tuple(records))
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def _record(
    entry: dict[str, Any],
    default_source: str | None,
    definition: LayerDef,
    frame: _Frame,
) -> LayerRecord:
    tiles = tuple(HexCoord(q, r, -q - r) for q, r in entry["tiles"])
    for tile in tiles:
        if not frame.extent.contains(hex_to_world(frame.spec, tile)):
            raise ValueError(f"tile [{tile.q}, {tile.r}] is outside the extent")
    source = entry.get("source", default_source)
    if source is None:
        raise ValueError("no source: set one for the file or the record")
    if source not in frame.sources:
        raise ValueError(f"source {source!r} is not in the sources catalog")
    return LayerRecord(
        tiles=tiles,
        value=definition.check_value(entry["value"]),
        source=source,
        validity=Validity(entry.get("valid_from"), entry.get("valid_to")),
    )
