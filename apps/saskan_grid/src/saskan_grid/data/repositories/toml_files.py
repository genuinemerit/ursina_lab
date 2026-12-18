"""
Read a TOML data file and check its shape against a JSON Schema.

Schemas live in ``saskan_grid.data.schemas`` and are named
``<kind>.schema.json``. Errors are ``ValueError`` naming the file and the
location inside it.
"""

import json
import tomllib
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import best_match

SCHEMA_PACKAGE = "saskan_grid.data.schemas"


@cache
def _validator(kind: str) -> Draft202012Validator:
    """Return the validator for ``<kind>.schema.json``, loaded once."""
    text = (
        resources.files(SCHEMA_PACKAGE)
        .joinpath(f"{kind}.schema.json")
        .read_text(encoding="utf-8")
    )
    return Draft202012Validator(json.loads(text))


def read_toml(path: Path, kind: str) -> dict[str, Any]:
    """
    Parse a TOML file and validate it against the named schema.

    Args:
        path: File to read.
        kind: Schema name, e.g. "layer" for layer.schema.json.

    Returns:
        The parsed TOML.

    Raises:
        ValueError: If the file cannot be read, is not valid TOML, or does
            not match the schema.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"{path}: cannot read: {exc}") from exc
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{path}: invalid TOML: {exc}") from exc
    error = best_match(_validator(kind).iter_errors(data))
    if error is not None:
        raise ValueError(f"{path}: {error.json_path}: {error.message}")
    return data
