"""
Load grid levels from TOML configuration.

The packaged ``grid.toml`` (next to this module) is used unless another file
is given. Each level is a ``[levels.<name>]`` table holding
``across_flats_km`` and an ``extent`` sub-table in km.
"""

import tomllib
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

from hex_inspector.domain.models.grid import Extent, GridSpec

DEFAULT_CONFIG_NAME = "grid.toml"
_EXTENT_FIELDS = ("min_x_km", "min_y_km", "max_x_km", "max_y_km")


@dataclass(frozen=True, slots=True)
class GridLevel:
    """A configured grid level: its layout and the rectangle of hexes it covers."""

    spec: GridSpec
    extent: Extent


def load_grid_level(level: str, path: Path | None = None) -> GridLevel:
    """
    Load one grid level from configuration.

    Args:
        level: Level name, e.g. "L0".
        path: Config file to read; defaults to the packaged grid.toml.

    Returns:
        The level's GridSpec and Extent.

    Raises:
        ValueError: If the file cannot be read or parsed, or the level, a field
            or a value is missing or invalid. The message names the file and
            the table or field.
    """
    source, data = _read_config(path)
    table_name = f"levels.{level}"
    levels = data.get("levels")
    table = levels.get(level) if isinstance(levels, dict) else None
    if not isinstance(table, dict):
        raise ValueError(f"{source}: no [{table_name}] table")

    size = _number(table, "across_flats_km", table_name, source)
    extent_table = table.get("extent")
    if not isinstance(extent_table, dict):
        raise ValueError(f"{source}: no [{table_name}.extent] table")
    bounds = [
        _number(extent_table, name, f"{table_name}.extent", source)
        for name in _EXTENT_FIELDS
    ]

    try:
        return GridLevel(GridSpec(level, size), Extent(*bounds))
    except ValueError as exc:
        raise ValueError(f"{source}: [{table_name}]: {exc}") from exc


def _read_config(path: Path | None) -> tuple[str, dict[str, Any]]:
    """Return a label for the source and the parsed TOML."""
    file: Traversable
    if path is None:
        source = f"{DEFAULT_CONFIG_NAME} (packaged)"
        file = resources.files(__package__).joinpath(DEFAULT_CONFIG_NAME)
    else:
        source = str(path)
        file = path
    try:
        text = file.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"{source}: cannot read: {exc}") from exc
    try:
        return source, tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{source}: invalid TOML: {exc}") from exc


def _number(table: dict[str, Any], name: str, table_name: str, source: str) -> float:
    """Return a numeric field as float, or raise ValueError naming it."""
    if name not in table:
        raise ValueError(f"{source}: [{table_name}] is missing {name}")
    value = table[name]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"{source}: [{table_name}] {name} must be a number, got {value!r}"
        )
    return float(value)
