"""Tests for tile colours and legend items."""

import pytest

from saskan_grid.domain.models import (
    NONE,
    Aggregate,
    Category,
    HexCoord,
    LayerDef,
    LayerValue,
    Unit,
    ValueKind,
)
from saskan_grid.presentation.coloring import (
    DEFAULT_HIGH,
    DEFAULT_LOW,
    Colorer,
    LegendItem,
    generated_color,
    legend_items,
    mix,
)
from saskan_grid.presentation.style import LayerStyle

A, B, C = HexCoord(0, 0, 0), HexCoord(1, -1, 0), HexCoord(0, 1, -1)
RED, BLUE = (1.0, 0.0, 0.0, 1.0), (0.0, 0.0, 1.0, 1.0)
ELEVATION = LayerDef(
    "elevation_m",
    Category.GEOGRAPHIC,
    ValueKind.NUM,
    Aggregate.MEAN,
    unit=Unit.M,
    value_range=(0, 1000),
)
DEPTH = LayerDef(
    "depth_m", Category.GEOGRAPHIC, ValueKind.NUM, Aggregate.MEAN, unit=Unit.M
)
LANDFORM = LayerDef(
    "landform",
    Category.GEOGRAPHIC,
    ValueKind.ENUM,
    Aggregate.MODE,
    values=("plains", "hills"),
)
POLITY = LayerDef(
    "polity", Category.POLITICAL, ValueKind.REF, Aggregate.MODE, catalog="polities"
)
CLAIMS = LayerDef(
    "claims", Category.POLITICAL, ValueKind.REFS, Aggregate.UNION, catalog="polities"
)


def colorer(
    definition: LayerDef,
    values: dict[HexCoord, LayerValue],
    style: LayerStyle | None = None,
) -> Colorer:
    """A Colorer with an empty style unless one is given."""
    return Colorer(definition, values, style or LayerStyle())


class TestGeneratedColor:
    """Stable colours from tags."""

    def test_stable(self) -> None:
        """The same tag always gives the same colour (fixed, not hash())."""
        assert generated_color("province.kahilaqor") == generated_color(
            "province.kahilaqor"
        )
        assert generated_color("landform.hills") == pytest.approx(
            generated_color("landform.hills")
        )

    def test_differs_and_opaque(self) -> None:
        """Different tags differ; colours are opaque and in range."""
        first = generated_color("province.kahilaqor")
        second = generated_color("province.kahilabeq")
        assert first != second
        for color in (first, second):
            assert color[3] == 1.0
            assert all(0.0 <= channel <= 1.0 for channel in color)

    def test_mix(self) -> None:
        """Colours average channel by channel."""
        assert mix([RED, BLUE]) == (0.5, 0.0, 0.5, 1.0)


class TestNum:
    """Gradients."""

    def test_range_and_clamp(self) -> None:
        """Values map over the registry range, clamped at both ends."""
        style = LayerStyle(low=(0.0, 0.0, 0.0, 1.0), high=(1.0, 1.0, 1.0, 1.0))
        rule = colorer(ELEVATION, {}, style)
        assert rule.value_color(500.0) == (0.5, 0.5, 0.5, 1.0)
        assert rule.value_color(-100.0) == (0.0, 0.0, 0.0, 1.0)
        assert rule.value_color(5000.0) == (1.0, 1.0, 1.0, 1.0)

    def test_data_span(self) -> None:
        """With no range, the values present set the span; defaults are grey."""
        rule = colorer(DEPTH, {A: 10.0, B: 30.0})
        assert rule.value_color(10.0) == DEFAULT_LOW
        assert rule.value_color(30.0) == DEFAULT_HIGH
        assert legend_items(rule) == [
            LegendItem(10.0, DEFAULT_LOW),
            LegendItem(30.0, DEFAULT_HIGH),
        ]

    def test_flat_or_empty_span(self) -> None:
        """One value, or none, gives the gradient's middle; empty legend."""
        middle = mix([DEFAULT_LOW, DEFAULT_HIGH])
        assert colorer(DEPTH, {A: 5.0}).value_color(5.0) == pytest.approx(middle)
        empty = colorer(DEPTH, {})
        assert empty.value_color(5.0) == pytest.approx(middle)
        assert not legend_items(empty)

    def test_range_legend_is_float(self) -> None:
        """Integer ranges from TOML still give float legend keys."""
        keys = [item.key for item in legend_items(colorer(ELEVATION, {}))]
        assert keys == [0.0, 1000.0]
        assert all(isinstance(key, float) for key in keys)


class TestKeys:
    """Enum values and catalog ids."""

    def test_enum(self) -> None:
        """Configured colours win; others are generated from layer.value."""
        rule = colorer(LANDFORM, {A: "hills"}, LayerStyle({"hills": RED}))
        assert rule.value_color("hills") == RED
        assert rule.value_color("plains") == generated_color("landform.plains")
        assert [item.key for item in legend_items(rule)] == ["plains", "hills"]

    def test_ref_legend(self) -> None:
        """Ids present, "none" first, then by id."""
        values: dict[HexCoord, LayerValue] = {
            A: "province.b",
            B: NONE,
            C: "province.a",
        }
        rule = colorer(POLITY, values, LayerStyle({NONE: BLUE}))
        assert [item.key for item in legend_items(rule)] == [
            NONE,
            "province.a",
            "province.b",
        ]
        assert rule.value_color(NONE) == BLUE

    def test_refs(self) -> None:
        """Lists average their colours; an empty list is no data."""
        style = LayerStyle({"region.a": RED, "region.b": BLUE})
        values: dict[HexCoord, LayerValue] = {
            A: ("region.a", "region.b"),
            B: (),
        }
        rule = colorer(CLAIMS, values, style)
        assert rule.value_color(("region.a", "region.b")) == (0.5, 0.0, 0.5, 1.0)
        assert rule.value_color(()) is None
        assert [item.key for item in legend_items(rule)] == ["region.a", "region.b"]
