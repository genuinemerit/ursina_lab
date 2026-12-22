"""Checks on the config JSON Schemas themselves (DD-016 D9)."""

import json
import tomllib
from importlib.resources import files
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from saskan_grid.infrastructure.config.toml_config import SCHEMA_PACKAGE, read_config
from saskan_grid.presentation.style import Action

CONFIG_PACKAGE = "saskan_grid.infrastructure.config"
NAMES = ("app", "display", "grid", "import_land_water", "import_polities")


def schema(name: str) -> dict[str, Any]:
    """Return a config schema, parsed."""
    text = files(SCHEMA_PACKAGE).joinpath(f"{name}.schema.json").read_text("utf-8")
    result: dict[str, Any] = json.loads(text)
    return result


def packaged(name: str) -> str:
    """Return the packaged config file's text."""
    return files(CONFIG_PACKAGE).joinpath(f"{name}.toml").read_text("utf-8")


@pytest.mark.parametrize("name", NAMES)
def test_schema_valid(name: str) -> None:
    """Each schema is valid JSON Schema, with no "$id" (Even Better TOML)."""
    Draft202012Validator.check_schema(schema(name))
    assert "$id" not in schema(name)


@pytest.mark.parametrize("name", NAMES)
def test_packaged_file_matches(name: str) -> None:
    """Each packaged file passes its schema and points at it (D7)."""
    assert not list(
        Draft202012Validator(schema(name)).iter_errors(tomllib.loads(packaged(name)))
    )
    first = packaged(name).splitlines()[0]
    assert first == f"#:schema schemas/{name}.schema.json"


@pytest.mark.parametrize("name", NAMES)
def test_unknown_key_rejected(tmp_path: Path, name: str) -> None:
    """A misspelt top-level table is refused, naming it (D3)."""
    path = tmp_path / f"{name}.toml"
    path.write_text("misspelt_table = 1\n" + packaged(name), encoding="utf-8")
    with pytest.raises(ValueError, match="'misspelt_table' was unexpected"):
        read_config(f"{name}.toml", path)


def test_keys_match_actions() -> None:
    """The [keys] table lists every action, and nothing else."""
    keys = schema("display")["properties"]["keys"]
    assert set(keys["properties"]) == set(Action)
    assert set(keys["required"]) == set(Action)
