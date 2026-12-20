"""
Write a layer as a readable TOML file (DD-012 D6).

Records keep their order. Tiles are written as ``[q, r]`` pairs, eight to a
line, as in the hand-written files. When every record has the same source it
is written once for the file; otherwise each record names its own.
"""

import json
from collections.abc import Sequence

from saskan_grid.domain.models.layer import LayerRecord
from saskan_grid.domain.models.registry import LayerValue

SCHEMA_LINE = "#:schema ../../../src/saskan_grid/data/schemas/layer.schema.json"
TILES_PER_LINE = 8


def layer_toml(
    name: str,
    grid: str,
    records: Sequence[LayerRecord],
    default_source: str,
    header: Sequence[str] = (),
) -> str:
    """
    Return the text of a layer file.

    Args:
        name: The layer name.
        grid: The grid level, e.g. "L0".
        records: The records, in order.
        default_source: The file's source when there are no records.
        header: Comment lines written under the schema line, without "#".
    """
    sources = {record.source for record in records}
    shared = sources.pop() if len(sources) == 1 else None
    if not records:
        shared = default_source
    lines = [SCHEMA_LINE]
    lines += [f"# {line}".rstrip() for line in header]
    lines += [f"layer = {_string(name)}", f"grid = {_string(grid)}"]
    if shared is not None:
        lines.append(f"source = {_string(shared)}")
    if not records:
        lines.append("records = []")
    for record in records:
        lines += ["", "[[records]]", "tiles = ["]
        pairs = [f"[{tile.q}, {tile.r}]" for tile in record.tiles]
        for start in range(0, len(pairs), TILES_PER_LINE):
            lines.append(
                "    " + ", ".join(pairs[start : start + TILES_PER_LINE]) + ","
            )
        lines += ["]", f"value = {value_toml(record.value)}"]
        if shared is None:
            lines.append(f"source = {_string(record.source)}")
        if record.validity.valid_from is not None:
            lines.append(f"valid_from = {record.validity.valid_from}")
        if record.validity.valid_to is not None:
            lines.append(f"valid_to = {record.validity.valid_to}")
    return "\n".join(lines) + "\n"


def value_toml(value: LayerValue) -> str:
    """
    Return a layer value as TOML.

    Example:
        >>> value_toml(0.35), value_toml("land"), value_toml(("a", "b"))
        ('0.35', '"land"', '["a", "b"]')
    """
    if isinstance(value, tuple):
        return "[" + ", ".join(_string(item) for item in value) + "]"
    if isinstance(value, str):
        return _string(value)
    return repr(float(value))


def _string(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)
