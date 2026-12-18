"""
Load grid levels from TOML configuration.

The packaged ``grid.toml`` (next to this module) is used unless another file
is given. Each level is a ``[levels.<name>]`` table holding
``across_flats_km`` and an ``extent`` sub-table in km.
"""

from dataclasses import dataclass
from pathlib import Path

from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.infrastructure.config.toml_config import number, read_config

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
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    table_name = f"levels.{level}"
    levels = data.get("levels")
    table = levels.get(level) if isinstance(levels, dict) else None
    if not isinstance(table, dict):
        raise ValueError(f"{source}: no [{table_name}] table")

    size = number(table, "across_flats_km", table_name, source)
    extent_table = table.get("extent")
    if not isinstance(extent_table, dict):
        raise ValueError(f"{source}: no [{table_name}.extent] table")
    bounds = [
        number(extent_table, name, f"{table_name}.extent", source)
        for name in _EXTENT_FIELDS
    ]

    try:
        return GridLevel(GridSpec(level, size), Extent(*bounds))
    except ValueError as exc:
        raise ValueError(f"{source}: [{table_name}]: {exc}") from exc
