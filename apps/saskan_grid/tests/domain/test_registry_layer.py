"""Tests for layer definitions, layers, sources, datasets and layer_on_day."""

import datetime

import pytest

from saskan_grid.domain.models import (
    Aggregate,
    Category,
    Dataset,
    Extent,
    GridSpec,
    HexCoord,
    Layer,
    LayerDef,
    LayerRecord,
    Registry,
    Source,
    Unit,
    Validity,
    ValueKind,
)
from saskan_grid.domain.services import layer_on_day, record_on_day

A = HexCoord(0, 0, 0)
B = HexCoord(1, -1, 0)
SRC = "source.test"

ELEVATION = LayerDef(
    "elevation_m",
    Category.GEOGRAPHIC,
    ValueKind.NUM,
    Aggregate.MEAN,
    unit=Unit.M,
    value_range=(-500.0, 9000.0),
)
LANDFORM = LayerDef(
    "landform",
    Category.GEOGRAPHIC,
    ValueKind.ENUM,
    Aggregate.MODE,
    values=("plains", "hills"),
)


class TestLayerDef:
    """Layer definitions are consistent with their kind."""

    def test_num_check_value(self) -> None:
        """Numbers in range come back as float."""
        assert ELEVATION.check_value(100) == 100.0
        assert isinstance(ELEVATION.check_value(100), float)

    @pytest.mark.parametrize("value", [9001, -501, "100", True, float("nan")])
    def test_num_rejects(self, value: object) -> None:
        """Out-of-range, non-numeric and non-finite values are rejected."""
        with pytest.raises(ValueError, match="elevation_m"):
            ELEVATION.check_value(value)

    def test_num_without_range(self) -> None:
        """Without a range any finite number is accepted."""
        area = LayerDef(
            "cultivated_km2",
            Category.GEOGRAPHIC,
            ValueKind.NUM,
            Aggregate.SUM,
            Unit.KM2,
        )
        assert area.check_value(-5) == -5.0

    def test_enum_check_value(self) -> None:
        """Enum values must be in the list."""
        assert LANDFORM.check_value("hills") == "hills"
        with pytest.raises(ValueError, match="one of plains, hills"):
            LANDFORM.check_value("swamp")
        with pytest.raises(ValueError):
            LANDFORM.check_value(1)

    @pytest.mark.parametrize(
        ("kwargs", "message"),
        [
            ({"name": "Elevation"}, "not a tag segment"),
            ({"aggregate": Aggregate.MODE}, "aggregate for num"),
            ({"unit": None}, "needs a unit"),
            ({"values": ("a",)}, "no values list"),
            ({"value_range": (5.0, 1.0)}, "min <= max"),
            ({"value_range": (0.0, float("inf"))}, "finite"),
        ],
    )
    def test_num_definition_errors(
        self, kwargs: dict[str, object], message: str
    ) -> None:
        """Inconsistent num definitions are rejected."""
        fields: dict[str, object] = {
            "name": "elevation_m",
            "category": Category.GEOGRAPHIC,
            "kind": ValueKind.NUM,
            "aggregate": Aggregate.MEAN,
            "unit": Unit.M,
        }
        fields.update(kwargs)
        with pytest.raises(ValueError, match=message):
            LayerDef(**fields)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        ("kwargs", "message"),
        [
            ({"aggregate": Aggregate.MEAN}, "aggregate for enum"),
            ({"unit": Unit.M}, "no unit or range"),
            ({"value_range": (0.0, 1.0)}, "no unit or range"),
            ({"values": ()}, "needs values"),
            ({"values": ("a", "a")}, "unique"),
            ({"values": ("Hills",)}, "not a tag segment"),
        ],
    )
    def test_enum_definition_errors(
        self, kwargs: dict[str, object], message: str
    ) -> None:
        """Inconsistent enum definitions are rejected."""
        fields: dict[str, object] = {
            "name": "landform",
            "category": Category.GEOGRAPHIC,
            "kind": ValueKind.ENUM,
            "aggregate": Aggregate.MODE,
            "values": ("plains",),
        }
        fields.update(kwargs)
        with pytest.raises(ValueError, match=message):
            LayerDef(**fields)  # type: ignore[arg-type]


class TestRegistry:
    """The registry maps names to definitions."""

    def test_lookup_and_read_only(self) -> None:
        """Definitions are found by name; the mapping cannot be changed."""
        registry = Registry({"landform": LANDFORM})
        assert registry.layers["landform"] is LANDFORM
        with pytest.raises(TypeError):
            registry.layers["x"] = LANDFORM  # type: ignore[index]

    def test_key_mismatch(self) -> None:
        """Keys must match definition names."""
        with pytest.raises(ValueError, match="does not match"):
            Registry({"terrain": LANDFORM})


class TestLayer:
    """Records and overlap rules."""

    def test_record_rules(self) -> None:
        """A record needs tiles, no duplicates, and a tag source."""
        with pytest.raises(ValueError, match="at least one tile"):
            LayerRecord((), "hills", SRC)
        with pytest.raises(ValueError, match="listed twice"):
            LayerRecord((A, B, A), "hills", SRC)
        with pytest.raises(ValueError, match="not a tag"):
            LayerRecord((A,), "hills", "testbed")

    def test_bad_value(self) -> None:
        """Values are checked against the definition, naming the record."""
        records = (LayerRecord((A,), "hills", SRC), LayerRecord((B,), "swamp", SRC))
        with pytest.raises(ValueError, match="record 2: layer landform"):
            Layer(LANDFORM, "L0", records)

    def test_overlap(self) -> None:
        """Two records for one tile may not share a day."""
        records = (
            LayerRecord((A, B), "hills", SRC, Validity(valid_to=10)),
            LayerRecord((B,), "plains", SRC, Validity(9, 20)),
        )
        with pytest.raises(ValueError, match=r"record 2: .*overlaps record 1"):
            Layer(LANDFORM, "L0", records)

    def test_layer_on_day(self) -> None:
        """Each tile takes the value of the record holding that day."""
        layer = Layer(
            LANDFORM,
            "L0",
            (
                LayerRecord((A,), "hills", SRC),
                LayerRecord((B,), "hills", SRC, Validity(valid_to=500)),
                LayerRecord((B,), "plains", SRC, Validity(500, 900)),
            ),
        )
        assert layer_on_day(layer, 499) == {A: "hills", B: "hills"}
        assert layer_on_day(layer, 500) == {A: "hills", B: "plains"}
        assert layer_on_day(layer, 900) == {A: "hills"}

    def test_record_on_day(self) -> None:
        """A tile's record on a day is the one whose validity holds."""
        before = LayerRecord((B,), "hills", SRC, Validity(valid_to=500))
        after = LayerRecord((B,), "plains", SRC, Validity(valid_from=500))
        layer = Layer(LANDFORM, "L0", (before, after))
        assert record_on_day(layer, B, 499) is before
        assert record_on_day(layer, B, 500) is after
        assert record_on_day(layer, A, 500) is None


class TestSourceAndDataset:
    """Source catalog entries and dataset consistency."""

    def test_source_tags(self) -> None:
        """Source id and name must be tags."""
        day = datetime.date(2026, 12, 18)
        assert Source("source.a", "source.a.name", day).notes == ""
        with pytest.raises(ValueError, match="not a tag"):
            Source("a", "source.a.name", day)

    def test_dataset_keys(self) -> None:
        """Dataset keys must match their entries; mappings are read-only."""
        spec, extent = GridSpec("L0", 40.0), Extent(-1.0, -1.0, 1.0, 1.0)
        source = Source(SRC, "source.test.name", datetime.date(2026, 1, 1))
        layer = Layer(LANDFORM, "L0", (LayerRecord((A,), "hills", SRC),))
        dataset = Dataset(spec, extent, {SRC: source}, {"landform": layer})
        with pytest.raises(TypeError):
            dataset.layers["x"] = layer  # type: ignore[index]
        with pytest.raises(ValueError, match="source key"):
            Dataset(spec, extent, {"source.other": source}, {})
        with pytest.raises(ValueError, match="layer key"):
            Dataset(spec, extent, {}, {"terrain": layer})
