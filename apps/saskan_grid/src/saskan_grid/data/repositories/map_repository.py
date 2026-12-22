"""
Load the property registry and map datasets from TOML.

A dataset is a folder::

    <dataset>/
    ├── dataset.toml      grid level, extent, notes, underlay
    ├── sources.toml      source catalog
    ├── polities.toml     polity catalog and memberships (optional)
    ├── districts.toml    district catalog (optional)
    └── layers/*.toml     one file per layer, named after the layer

Each file is checked against its JSON Schema, then built into domain models,
which check their own rules. Checks that span files are made here. Every
error is a ``ValueError`` naming the file and, for layer records and catalog
entries, their number (from 1).
"""

import datetime
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from saskan_grid.data.repositories.toml_files import read_toml
from saskan_grid.domain.models.catalog import ImageAlignment, Source
from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.district import District
from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.layer import Layer, LayerRecord
from saskan_grid.domain.models.names import NameRecord
from saskan_grid.domain.models.polity import (
    Boundary,
    Membership,
    Polity,
    PolityCatalog,
    PolityLevel,
)
from saskan_grid.domain.models.registry import (
    NONE,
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
POLITIES_FILE = "polities.toml"
DISTRICTS_FILE = "districts.toml"
LAYERS_DIR = "layers"


@dataclass(frozen=True, slots=True)
class _Frame:
    """What a layer's records are checked against: the dataset's grid and catalogs."""

    spec: GridSpec
    extent: Extent
    sources: Mapping[str, Source]
    # Catalog name (as a layer's ``catalog`` gives it) -> entry id -> validity.
    catalogs: Mapping[str, Mapping[str, Validity]]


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

    sources = _load_sources(folder / SOURCES_FILE, folder.parent)
    polities = _load_polities(folder / POLITIES_FILE)
    districts = _load_districts(folder / DISTRICTS_FILE)
    catalogs = {
        "polities": {key: p.validity for key, p in polities.polities.items()},
        "districts": {key: d.validity for key, d in districts.items()},
    }
    return Dataset(
        spec=spec,
        extent=extent,
        sources=sources,
        layers=_load_layers(
            folder / LAYERS_DIR, registry, _Frame(spec, extent, sources, catalogs)
        ),
        polities=polities,
        districts=districts,
        notes=header.get("notes", ""),
        underlay=_underlay(header.get("underlay"), sources, dataset_path),
    )


def _underlay(
    underlay: str | None, sources: Mapping[str, Source], path: Path
) -> str | None:
    """Check the underlay here, so the error names dataset.toml."""
    if underlay is not None:
        source = sources.get(underlay)
        if source is None:
            raise ValueError(f"{path}: underlay {underlay!r} is not a source")
        if source.image is None:
            raise ValueError(f"{path}: underlay {underlay!r} has no image")
    return underlay


def _load_layers(
    layer_dir: Path, registry: Registry, frame: _Frame
) -> dict[str, Layer]:
    layers: dict[str, Layer] = {}
    paths = sorted(layer_dir.glob("*.toml")) if layer_dir.is_dir() else []
    for path in paths:
        layer = _load_layer(path, registry, frame)
        layers[layer.definition.name] = layer
    return layers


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
        catalog=table.get("catalog"),
    )


def _load_sources(path: Path, root: Path) -> dict[str, Source]:
    """Load the source catalog; image files are relative to the root."""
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
                image=_image(entry.get("image"), root),
            )
        except ValueError as exc:
            raise ValueError(f"{where}: {exc}") from exc
    return sources


def _image(table: dict[str, Any] | None, root: Path) -> ImageAlignment | None:
    if table is None:
        return None
    if not (root / table["file"]).is_file():
        raise ValueError(f"image file {table['file']!r} not found under {root}")
    column, row = table["origin_px"]
    return ImageAlignment(
        file=table["file"],
        width_px=table["width_px"],
        height_px=table["height_px"],
        km_per_px=table["km_per_px"],
        origin_px=(column, row),
        ignore_px=tuple(
            (left, top, right, bottom)
            for left, top, right, bottom in table.get("ignore_px", [])
        ),
    )


def _validity(entry: dict[str, Any]) -> Validity:
    return Validity(entry.get("valid_from"), entry.get("valid_to"))


def _names(entry: dict[str, Any]) -> tuple[NameRecord, ...]:
    return tuple(NameRecord(item["name"], _validity(item)) for item in entry["names"])


def _load_polities(path: Path) -> PolityCatalog:
    if not path.exists():
        return PolityCatalog()
    data = read_toml(path, "polities")
    polities: dict[str, Polity] = {}
    for index, entry in enumerate(data["polities"], start=1):
        where = f"{path}: polity {index}"
        if entry["id"] in polities:
            raise ValueError(f"{where}: duplicate id {entry['id']}")
        try:
            polities[entry["id"]] = Polity(
                id=entry["id"],
                level=PolityLevel(entry["level"]),
                names=_names(entry),
                boundary=Boundary(entry["boundary"]),
                title=entry.get("title"),
                validity=_validity(entry),
            )
        except ValueError as exc:
            raise ValueError(f"{where}: {exc}") from exc
    links: list[Membership] = []
    for index, entry in enumerate(data.get("memberships", []), start=1):
        try:
            links.append(Membership(entry["child"], entry["parent"], _validity(entry)))
        except ValueError as exc:
            raise ValueError(f"{path}: membership {index}: {exc}") from exc
    try:
        return PolityCatalog(polities, tuple(links))
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def _load_districts(path: Path) -> dict[str, District]:
    if not path.exists():
        return {}
    data = read_toml(path, "districts")
    districts: dict[str, District] = {}
    for index, entry in enumerate(data["districts"], start=1):
        where = f"{path}: district {index}"
        if entry["id"] in districts:
            raise ValueError(f"{where}: duplicate id {entry['id']}")
        try:
            districts[entry["id"]] = District(
                id=entry["id"],
                names=_names(entry),
                kind=entry["kind"],
                official=entry["official"],
                boundary=Boundary(entry["boundary"]),
                validity=_validity(entry),
            )
        except ValueError as exc:
            raise ValueError(f"{where}: {exc}") from exc
    return districts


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
    tiles = tuple(HexCoord.from_axial(q, r) for q, r in entry["tiles"])
    for tile in tiles:
        if not frame.extent.contains(hex_to_world(frame.spec, tile)):
            raise ValueError(f"tile [{tile.q}, {tile.r}] is outside the extent")
    source = entry.get("source", default_source)
    if source is None:
        raise ValueError("no source: set one for the file or the record")
    if source not in frame.sources:
        raise ValueError(f"source {source!r} is not in the sources catalog")
    value = definition.check_value(entry["value"])
    validity = _validity(entry)
    if definition.catalog is not None:
        _check_refs(value, validity, definition.catalog, frame)
    return LayerRecord(tiles=tiles, value=value, source=source, validity=validity)


def _check_refs(
    value: object, validity: Validity, catalog_name: str, frame: _Frame
) -> None:
    """Check that each id exists and outlasts the record (DD-005 D8)."""
    catalog = frame.catalogs.get(catalog_name)
    if catalog is None:
        raise ValueError(f"unknown catalog {catalog_name!r}")
    ids = value if isinstance(value, tuple) else (value,)
    for entry_id in ids:
        if entry_id == NONE:
            continue
        if entry_id not in catalog:
            raise ValueError(f"{entry_id} is not in the {catalog_name} catalog")
        if not validity.within(catalog[entry_id]):
            raise ValueError(
                f"record {validity} lies outside {entry_id} {catalog[entry_id]}"
            )
