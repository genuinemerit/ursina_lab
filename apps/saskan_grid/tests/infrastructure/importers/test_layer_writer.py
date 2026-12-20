"""Tests for writing readable layer files (DD-012 D6)."""

from pathlib import Path

from saskan_grid.data.repositories import load_dataset, load_registry
from saskan_grid.domain.models import GridSpec, HexCoord, LayerRecord, Validity
from saskan_grid.infrastructure.importers.layer_writer import layer_toml, value_toml


def tile(q: int, r: int) -> HexCoord:
    """Return the tile at axial (q, r)."""
    return HexCoord(q, r, -q - r)


def test_values() -> None:
    """Numbers, strings and id lists are written as TOML."""
    assert value_toml(0.35) == "0.35"
    assert value_toml(1.0) == "1.0"
    assert value_toml("land") == '"land"'
    assert value_toml(("a", "b")) == '["a", "b"]'


def test_layout() -> None:
    """Shared source once; eight tiles to a line; header comments."""
    tiles = tuple(tile(q, 0) for q in range(9))
    text = layer_toml(
        "surface", "L0", [LayerRecord(tiles, "land", "s.a")], "s.x", ["Made.", ""]
    )
    assert text == (
        "#:schema ../../../src/saskan_grid/data/schemas/layer.schema.json\n"
        "# Made.\n"
        "#\n"
        'layer = "surface"\n'
        'grid = "L0"\n'
        'source = "s.a"\n'
        "\n"
        "[[records]]\n"
        "tiles = [\n"
        "    [0, 0], [1, 0], [2, 0], [3, 0], [4, 0], [5, 0], [6, 0], [7, 0],\n"
        "    [8, 0],\n"
        "]\n"
        'value = "land"\n'
    )


def test_empty() -> None:
    """No records: the default source and an empty list."""
    text = layer_toml("surface", "L0", [], "s.x")
    assert text.endswith('source = "s.x"\nrecords = []\n')


def test_mixed_sources_and_days() -> None:
    """Records name their own source when sources differ, and their days."""
    records = [
        LayerRecord((tile(0, 0),), "land", "s.a", Validity(3, 9)),
        LayerRecord((tile(1, 0),), "water", "s.b"),
    ]
    text = layer_toml("surface", "L0", records, "s.x")
    assert "\nsource" not in text.split("[[records]]")[0]
    assert 'source = "s.a"\nvalid_from = 3\nvalid_to = 9\n' in text
    assert 'source = "s.b"\n' in text


def test_reloads(map_root: Path) -> None:
    """Written files pass the schema and load back to the same records."""
    records = (
        LayerRecord((tile(0, 0), tile(1, 0)), 0.5, "source.map"),
        LayerRecord((tile(-1, 0),), 1.0, "source.hand", Validity(None, 10)),
    )
    folder = map_root / "test"
    path = folder / "layers" / "water_fraction.toml"
    path.write_text(layer_toml("water_fraction", "L0", records, "x.y"), "utf-8")
    dataset = load_dataset(
        folder, load_registry(map_root / "registry.toml"), lambda _: GridSpec("L0", 40)
    )
    assert dataset.layers["water_fraction"].records == records
