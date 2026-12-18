"""Tests for loading the registry and datasets from TOML."""

from pathlib import Path

import pytest

from saskan_grid.data.repositories import load_dataset, load_registry
from saskan_grid.domain.models import Dataset, GridSpec, HexCoord, Validity

REGISTRY = """
[layers.landform]
category = "geographic"
kind = "enum"
values = ["plains", "hills"]
aggregate = "mode"

[layers.elevation_m]
category = "geographic"
kind = "num"
unit = "m"
range = [-500, 9000]
aggregate = "mean"
"""

DATASET = """
level = "L0"
notes = "fixture"

[extent]
min_x_km = -100.0
min_y_km = -100.0
max_x_km = 100.0
max_y_km = 100.0
"""

SOURCES = """
[[sources]]
id = "source.test"
name = "source.test.name"
date = "2026-12-18"

[[sources]]
id = "source.survey"
name = "source.survey.name"
date = "2026-01-02"
notes = "second source"
"""

LANDFORM = """
layer = "landform"
grid = "L0"
source = "source.test"

[[records]]
tiles = [[0, 0], [1, -1]]
value = "hills"

[[records]]
tiles = [[0, 1]]
value = "hills"
valid_to = 500
source = "source.survey"

[[records]]
tiles = [[0, 1]]
value = "plains"
valid_from = 500
"""

ELEVATION = """
layer = "elevation_m"
grid = "L0"
source = "source.test"

[[records]]
tiles = [[0, 0]]
value = 120
"""


def spec_for_level(level: str) -> GridSpec:
    """Stand-in for grid.toml: only L0 is configured."""
    if level == "L0":
        return GridSpec("L0", 40.0)
    raise ValueError(f"no [levels.{level}] table")


def write(
    tmp_path: Path,
    *,
    registry: str = REGISTRY,
    dataset: str | None = DATASET,
    sources: str | None = SOURCES,
    layers: dict[str, str] | None = None,
) -> tuple[Path, Path]:
    """Write a registry and a dataset folder; return their paths."""
    registry_path = tmp_path / "registry.toml"
    registry_path.write_text(registry, encoding="utf-8")
    folder = tmp_path / "ds"
    (folder / "layers").mkdir(parents=True)
    if dataset is not None:
        (folder / "dataset.toml").write_text(dataset, encoding="utf-8")
    if sources is not None:
        (folder / "sources.toml").write_text(sources, encoding="utf-8")
    if layers is None:
        layers = {"landform": LANDFORM, "elevation_m": ELEVATION}
    for name, text in layers.items():
        (folder / "layers" / f"{name}.toml").write_text(text, encoding="utf-8")
    return registry_path, folder


def load(tmp_path: Path, **files: object) -> Dataset:
    """Write files and load the dataset."""
    registry_path, folder = write(tmp_path, **files)  # type: ignore[arg-type]
    return load_dataset(folder, load_registry(registry_path), spec_for_level)


class TestValidDataset:
    """A correct dataset loads into domain models."""

    def test_loads(self, tmp_path: Path) -> None:
        """Header, sources and layers are all loaded."""
        dataset = load(tmp_path)
        assert dataset.spec == GridSpec("L0", 40.0)
        assert dataset.notes == "fixture"
        assert set(dataset.sources) == {"source.test", "source.survey"}
        assert dataset.sources["source.survey"].notes == "second source"
        assert set(dataset.layers) == {"landform", "elevation_m"}

    def test_records(self, tmp_path: Path) -> None:
        """Tiles, values, validity and sources come through, with overrides."""
        landform = load(tmp_path).layers["landform"]
        first, second, third = landform.records
        assert first.tiles == (HexCoord(0, 0, 0), HexCoord(1, -1, 0))
        assert first.source == "source.test"
        assert second.source == "source.survey"
        assert second.validity == Validity(valid_to=500)
        assert third.validity == Validity(valid_from=500)

    def test_num_values_are_float(self, tmp_path: Path) -> None:
        """Integer values in num layers are stored as float."""
        record = load(tmp_path).layers["elevation_m"].records[0]
        assert record.value == 120.0
        assert isinstance(record.value, float)

    def test_no_layers_folder(self, tmp_path: Path) -> None:
        """A dataset without layers is valid."""
        registry_path, folder = write(tmp_path, layers={})
        (folder / "layers").rmdir()
        dataset = load_dataset(folder, load_registry(registry_path), spec_for_level)
        assert not dataset.layers


class TestFileErrors:
    """Unreadable files, bad TOML and schema violations name the file."""

    def test_missing_dataset_file(self, tmp_path: Path) -> None:
        """dataset.toml is required."""
        with pytest.raises(ValueError, match=r"dataset\.toml: cannot read"):
            load(tmp_path, dataset=None)

    def test_missing_sources_file(self, tmp_path: Path) -> None:
        """sources.toml is required."""
        with pytest.raises(ValueError, match=r"sources\.toml: cannot read"):
            load(tmp_path, sources=None)

    def test_invalid_toml(self, tmp_path: Path) -> None:
        """Syntax errors are reported."""
        with pytest.raises(ValueError, match=r"landform\.toml: invalid TOML"):
            load(tmp_path, layers={"landform": "layer = \n"})

    @pytest.mark.parametrize(
        ("files", "where"),
        [
            ({"registry": REGISTRY.replace('unit = "m"', 'unti = "m"')}, "registry"),
            (
                {"registry": REGISTRY.replace('kind = "num"', 'kind = "number"')},
                "registry",
            ),
            (
                {
                    "registry": REGISTRY.replace(
                        'aggregate = "mean"', 'aggregate = "mode"'
                    )
                },
                "registry",
            ),
            (
                {"registry": REGISTRY + 'values = ["a"]\n'},
                "registry",
            ),
            ({"dataset": DATASET.replace("min_x_km", "minx_km")}, "dataset"),
            ({"dataset": DATASET.replace('level = "L0"', "")}, "dataset"),
            ({"sources": SOURCES.replace('"2026-12-18"', '"18-12-2026"')}, "sources"),
            (
                {"sources": SOURCES.replace('id = "source.test"', 'id = "test"')},
                "sources",
            ),
            (
                {"layers": {"landform": LANDFORM.replace("tiles =", "tile =")}},
                "landform",
            ),
            (
                {"layers": {"landform": LANDFORM.replace("[1, -1]", "[1, -1, 0]")}},
                "landform",
            ),
            (
                {
                    "layers": {
                        "landform": LANDFORM.replace("valid_to = 500", "valid_to = 5.5")
                    }
                },
                "landform",
            ),
        ],
    )
    def test_schema_errors(
        self, tmp_path: Path, files: dict[str, object], where: str
    ) -> None:
        """Misspelt keys, wrong types and bad patterns fail the schema."""
        with pytest.raises(ValueError, match=rf"{where}\.toml: \$"):
            load(tmp_path, **files)


class TestMeaningErrors:
    """Rules a schema cannot express, each naming the file and record."""

    def test_registry_range(self, tmp_path: Path) -> None:
        """A range with min > max is rejected, naming the layer."""
        registry = REGISTRY.replace("range = [-500, 9000]", "range = [9000, -500]")
        with pytest.raises(ValueError, match=r"\[layers\.elevation_m\]: .*min <= max"):
            load(tmp_path, registry=registry)

    def test_unknown_level(self, tmp_path: Path) -> None:
        """The dataset level must be configured."""
        with pytest.raises(ValueError, match=r"dataset\.toml: no \[levels\.L9\]"):
            load(tmp_path, dataset=DATASET.replace('"L0"', '"L9"'))

    def test_inverted_extent(self, tmp_path: Path) -> None:
        """The extent must have min <= max."""
        dataset = DATASET.replace("min_x_km = -100.0", "min_x_km = 200.0")
        with pytest.raises(ValueError, match=r"dataset\.toml: min_x_km .* exceeds"):
            load(tmp_path, dataset=dataset)

    def test_duplicate_source(self, tmp_path: Path) -> None:
        """Source ids are unique."""
        sources = SOURCES.replace('"source.survey"', '"source.test"')
        with pytest.raises(ValueError, match="source 2: duplicate id source.test"):
            load(tmp_path, sources=sources)

    def test_impossible_date(self, tmp_path: Path) -> None:
        """Dates must exist."""
        sources = SOURCES.replace("2026-12-18", "2026-02-30")
        with pytest.raises(ValueError, match=r"sources\.toml: source 1"):
            load(tmp_path, sources=sources)

    def test_layer_not_in_registry(self, tmp_path: Path) -> None:
        """Every layer file must be declared in the registry."""
        text = LANDFORM.replace('layer = "landform"', 'layer = "biome"')
        with pytest.raises(ValueError, match="'biome' is not in the registry"):
            load(tmp_path, layers={"biome": text})

    def test_file_name_mismatch(self, tmp_path: Path) -> None:
        """A layer file is named after its layer."""
        with pytest.raises(ValueError, match=r"named landform\.toml"):
            load(tmp_path, layers={"terrain": LANDFORM})

    def test_grid_mismatch(self, tmp_path: Path) -> None:
        """A layer's grid is the dataset's level."""
        text = LANDFORM.replace('grid = "L0"', 'grid = "L1"')
        with pytest.raises(ValueError, match="grid 'L1' does not match"):
            load(tmp_path, layers={"landform": text})

    def test_tile_outside_extent(self, tmp_path: Path) -> None:
        """Every tile lies inside the dataset extent."""
        text = LANDFORM.replace("[1, -1]", "[5, 0]")
        with pytest.raises(ValueError, match=r"record 1: tile \[5, 0\] is outside"):
            load(tmp_path, layers={"landform": text})

    def test_unknown_source(self, tmp_path: Path) -> None:
        """Sources must be in the catalog."""
        text = LANDFORM.replace('"source.survey"', '"source.other"')
        with pytest.raises(ValueError, match="record 2: source 'source.other'"):
            load(tmp_path, layers={"landform": text})

    def test_no_source(self, tmp_path: Path) -> None:
        """Each record needs a source from the file or itself."""
        text = LANDFORM.replace('source = "source.test"\n', "", 1)
        with pytest.raises(ValueError, match="record 1: no source"):
            load(tmp_path, layers={"landform": text})

    def test_bad_value(self, tmp_path: Path) -> None:
        """Values must fit the layer definition."""
        text = ELEVATION.replace("value = 120", "value = 12000")
        with pytest.raises(ValueError, match=r"elevation_m\.toml: record 1: .*outside"):
            load(tmp_path, layers={"elevation_m": text})

    def test_wrong_value_type(self, tmp_path: Path) -> None:
        """An enum layer rejects numbers."""
        text = LANDFORM.replace('value = "hills"', "value = 3", 1)
        with pytest.raises(ValueError, match="record 1: layer landform: value must be"):
            load(tmp_path, layers={"landform": text})

    def test_duplicate_tile(self, tmp_path: Path) -> None:
        """A record lists each tile once."""
        text = LANDFORM.replace("[[0, 0], [1, -1]]", "[[0, 0], [0, 0]]")
        with pytest.raises(ValueError, match="record 1: tile .* listed twice"):
            load(tmp_path, layers={"landform": text})

    def test_empty_interval(self, tmp_path: Path) -> None:
        """valid_from must be before valid_to."""
        text = LANDFORM.replace("valid_to = 500", "valid_from = 600\nvalid_to = 500")
        with pytest.raises(ValueError, match="record 2: valid_from"):
            load(tmp_path, layers={"landform": text})

    def test_overlap(self, tmp_path: Path) -> None:
        """Records for one tile may not overlap in time."""
        text = LANDFORM.replace("valid_from = 500", "valid_from = 499")
        with pytest.raises(
            ValueError, match=r"landform\.toml: record 3: .*overlaps record 2"
        ):
            load(tmp_path, layers={"landform": text})
