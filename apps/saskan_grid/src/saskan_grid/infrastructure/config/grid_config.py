"""
Load grid levels from TOML configuration.

The packaged ``grid.toml`` (next to this module) is used unless another file
is given. Each level is a ``[levels.<name>]`` table holding
``across_flats_km`` and an ``extent`` sub-table in km.
"""

from dataclasses import dataclass
from pathlib import Path

from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.infrastructure.config.toml_config import read_config

DEFAULT_CONFIG_NAME = "grid.toml"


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
    table = data["levels"].get(level)
    if table is None:
        raise ValueError(f"{source}: no [levels.{level}] table")
    try:
        return GridLevel(
            GridSpec(level, float(table["across_flats_km"])),
            Extent(**{key: float(value) for key, value in table["extent"].items()}),
        )
    except ValueError as exc:
        raise ValueError(f"{source}: [levels.{level}]: {exc}") from exc


def level_below(level: str, path: Path | None = None) -> str:
    """
    Return the name of the next finer level: the one after ``level`` in the file.

    Raises:
        ValueError: If the file cannot be read, or ``level`` is missing or is
            the finest level configured.
    """
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    names: list[str] = list(data["levels"])
    if level not in names:
        raise ValueError(f"{source}: no [levels.{level}] table")
    index = names.index(level) + 1
    if index == len(names):
        raise ValueError(f"{source}: no level below {level}")
    return names[index]
