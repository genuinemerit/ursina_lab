"""Checks on the JSON Schema files themselves (DD-013)."""

import json
from importlib.resources import files


def test_no_relative_ids() -> None:
    """
    No schema sets "$id": Even Better TOML (Taplo) rejects a schema whose
    "$id" is a bare file name, so the editor would check nothing.
    """
    schemas = [
        path
        for path in files("saskan_grid.data.schemas").iterdir()
        if path.name.endswith(".schema.json")
    ]
    assert len(schemas) == 7
    for path in schemas:
        assert "$id" not in json.loads(path.read_text("utf-8")), path.name
