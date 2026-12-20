"""
Load a glossary (tag -> display text) from TOML.

A tag is its own path in the file: ``landform.hills = "Hills"`` and a
``[landform]`` table holding ``hills = "Hills"`` are the same entry. The file
is checked against ``glossary.schema.json`` and flattened into tags.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from saskan_grid.data.repositories.toml_files import read_toml
from saskan_grid.domain.models.glossary import Glossary


def load_glossary(path: Path) -> Glossary:
    """
    Load a glossary file.

    Raises:
        ValueError: If the file is unreadable, malformed or has a bad key.
    """
    data = read_toml(path, "glossary")
    # The schema allows only segment-shaped keys under top-level tables, so
    # every flattened key is a valid tag.
    return Glossary(dict(_flatten(data, "")))


def _flatten(table: dict[str, Any], prefix: str) -> Iterator[tuple[str, str]]:
    for key, value in table.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            yield from _flatten(value, path)
        else:
            yield path, value
