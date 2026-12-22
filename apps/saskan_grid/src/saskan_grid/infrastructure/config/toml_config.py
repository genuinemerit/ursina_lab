"""
Shared reading of TOML configuration files.

Config files ship next to their loaders in this package. A loader reads the
packaged file by default, or another file if a path is given. Every file is
checked against its schema in ``schemas/`` (``grid.toml`` against
``grid.schema.json``) before the loader sees it (DD-016), so loaders read
fields directly and check only what a schema cannot.
"""

from importlib import resources
from pathlib import Path
from typing import Any

from saskan_grid.data.repositories.toml_files import check_toml

SCHEMA_PACKAGE = f"{__package__}.schemas"


def read_config(name: str, path: Path | None) -> tuple[str, dict[str, Any]]:
    """
    Return a label for the source and the parsed, schema-checked TOML.

    Args:
        name: File name of the packaged config, e.g. "grid.toml"; also names
            its schema.
        path: Another file to read instead, or None for the packaged one.

    Raises:
        ValueError: If the file cannot be read, is not valid TOML, or does
            not match its schema.
    """
    if path is None:
        source = f"{name} (packaged)"
        file = resources.files(__package__).joinpath(name)
    else:
        source, file = str(path), path
    try:
        content = file.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"{source}: cannot read: {exc}") from exc
    kind = name.removesuffix(".toml")
    return source, check_toml(content, source, kind, SCHEMA_PACKAGE)
