"""
Shared reading of TOML configuration files.

Config files ship next to their loaders in this package. A loader reads the
packaged file by default, or another file if a path is given.
"""

import tomllib
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any


def read_config(name: str, path: Path | None) -> tuple[str, dict[str, Any]]:
    """
    Return a label for the source and the parsed TOML.

    Args:
        name: File name of the packaged config, e.g. "grid.toml".
        path: Another file to read instead, or None for the packaged one.

    Raises:
        ValueError: If the file cannot be read or is not valid TOML.
    """
    file: Traversable
    if path is None:
        source = f"{name} (packaged)"
        file = resources.files(__package__).joinpath(name)
    else:
        source = str(path)
        file = path
    try:
        content = file.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"{source}: cannot read: {exc}") from exc
    try:
        return source, tomllib.loads(content)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{source}: invalid TOML: {exc}") from exc


def required_table(
    data: dict[str, Any], name: str, source: str, prefix: str = ""
) -> dict[str, Any]:
    """
    Return a required table, or raise ValueError naming it.

    Args:
        data: The parsed file, or an enclosing table.
        name: The table's name within data.
        source: The file label for messages.
        prefix: Enclosing table names for messages, e.g. "borders.".
    """
    found = data.get(name)
    if not isinstance(found, dict):
        raise ValueError(f"{source}: no [{prefix}{name}] table")
    return found


def number(table: dict[str, Any], name: str, table_name: str, source: str) -> float:
    """Return a numeric field as float, or raise ValueError naming it."""
    if name not in table:
        raise ValueError(f"{source}: [{table_name}] is missing {name}")
    value = table[name]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"{source}: [{table_name}] {name} must be a number, got {value!r}"
        )
    return float(value)


def whole(table: dict[str, Any], name: str, table_name: str, source: str) -> int:
    """Return a whole-number field, or raise ValueError naming it."""
    value = number(table, name, table_name, source)
    if isinstance(table[name], float):
        raise ValueError(
            f"{source}: [{table_name}] {name} must be a whole number, "
            f"got {table[name]!r}"
        )
    return int(value)


def text(table: dict[str, Any], name: str, table_name: str, source: str) -> str:
    """Return a non-empty string field, or raise ValueError naming it."""
    if name not in table:
        raise ValueError(f"{source}: [{table_name}] is missing {name}")
    value = table[name]
    if not isinstance(value, str) or not value:
        raise ValueError(
            f"{source}: [{table_name}] {name} must be a non-empty string, "
            f"got {value!r}"
        )
    return value
