"""
Read a TOML data file and check its shape against a JSON Schema.

Data schemas live in ``saskan_grid.data.schemas``, config schemas in
``saskan_grid.infrastructure.config.schemas`` (DD-016); each is named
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
def _validator(package: str, kind: str) -> Draft202012Validator:
    """Return the validator for ``<kind>.schema.json`` in a package, loaded once."""
    text = (
        resources.files(package)
        .joinpath(f"{kind}.schema.json")
        .read_text(encoding="utf-8")
    )
    return Draft202012Validator(json.loads(text))


def read_toml(path: Path, kind: str, package: str = SCHEMA_PACKAGE) -> dict[str, Any]:
    """
    Parse a TOML file and validate it against the named schema.

    Args:
        path: File to read.
        kind: Schema name, e.g. "layer" for layer.schema.json.
        package: Package holding the schema; the data schemas by default.

    Raises:
        ValueError: If the file cannot be read, is not valid TOML, or does
            not match the schema.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"{path}: cannot read: {exc}") from exc
    return check_toml(text, str(path), kind, package)


def check_toml(
    text: str, label: str, kind: str, package: str = SCHEMA_PACKAGE
) -> dict[str, Any]:
    """
    Parse TOML text and validate it against the named schema.

    Args:
        text: The TOML.
        label: Where it came from, to start error messages.
        kind: Schema name.
        package: Package holding the schema.

    Raises:
        ValueError: If the text is not valid TOML or does not match the
            schema. The message gives the label and the place, e.g.
            ``$.records[2].value``.
    """
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{label}: invalid TOML: {exc}") from exc
    error = best_match(_validator(package, kind).iter_errors(data))
    if error is not None:
        # A schema may give a readable message for a rule, e.g. a colour pattern.
        message = (
            error.schema.get("errorMessage") if error.validator == "pattern" else None
        )
        text = f"{error.instance!r} {message}" if message else error.message
        raise ValueError(f"{label}: {error.json_path}: {text}")
    return data
