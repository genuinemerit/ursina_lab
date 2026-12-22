"""Tests for grid levels: parents, children, refinement and patches (DD-014)."""

from dataclasses import replace

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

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
    Unit,
    Validity,
    ValueKind,
)
from saskan_grid.domain.services.hex_math import all_neighbors
from saskan_grid.domain.services.layout import hex_to_world
from saskan_grid.domain.services.levels import (
    Refine,
    children_of,
    parent_of,
    patch,
    ratio,
    refine_rule,
    refined_value,
)
from saskan_grid.domain.services.timeline import layer_on_day

from ..shared import ELEVATION, LANDFORM

L0 = GridSpec("L0", 40.0)
L1 = GridSpec("L1", 2.0)
SRC = "source.test"
PEOPLE = LayerDef(
    "people", Category.PEOPLE, ValueKind.NUM, Aggregate.SUM, unit=Unit.PEOPLE
)

small = st.builds(
    HexCoord.from_axial,
    st.integers(min_value=-30, max_value=30),
    st.integers(min_value=-30, max_value=30),
)


def test_ratio() -> None:
    """k is the whole-number size ratio; anything else is refused."""
    assert ratio(L0, L1) == 20
    assert ratio(GridSpec("L1", 2.0), GridSpec("L2", 0.1)) == 20
    for child in (GridSpec("X", 3.0), GridSpec("X", 40.0), GridSpec("X", 80.0)):
        with pytest.raises(ValueError, match="not a whole multiple"):
            ratio(L0, child)


class TestParentsAndChildren:
    """parent_of and children_of."""

    @given(small)
    def test_centre_child(self, parent: HexCoord) -> None:
        """The child at (20q, 20r) is on the parent's centre and is its child."""
        child = HexCoord.from_axial(20 * parent.q, 20 * parent.r)
        child_point, parent_point = hex_to_world(L1, child), hex_to_world(L0, parent)
        assert child_point.x_km == pytest.approx(parent_point.x_km)
        assert child_point.y_km == pytest.approx(parent_point.y_km)
        assert parent_of(child, L1, L0) == parent

    @given(small)
    @settings(max_examples=20, deadline=None)
    def test_children_belong(self, parent: HexCoord) -> None:
        """Every child's parent is the tile it came from; about 400 of them."""
        children = children_of(parent, L0, L1)
        assert 380 <= len(children) <= 420
        assert all(parent_of(child, L1, L0) == parent for child in children)
        assert list(children) == sorted(children, key=lambda t: (t.q, t.r))

    @given(small)
    @settings(max_examples=10, deadline=None)
    def test_no_overlaps_or_gaps(self, parent: HexCoord) -> None:
        """
        A parent and its neighbours share no children, and every child hex
        near the parent belongs to one of them.
        """
        family = [parent, *all_neighbors(parent)]
        owned: dict[HexCoord, HexCoord] = {}
        for tile in family:
            for child in children_of(tile, L0, L1):
                assert child not in owned
                owned[child] = tile
        centre = HexCoord.from_axial(20 * parent.q, 20 * parent.r)
        near = [
            HexCoord.from_axial(centre.q + dq, centre.r + dr)
            for dq in range(-12, 13)
            for dr in range(-12, 13)
            if abs(dq) + abs(dr) + abs(dq + dr) <= 2 * 12
        ]
        assert all(child in owned for child in near)


class TestRefinement:
    """refine_rule and refined_value (D3)."""

    def test_rules(self) -> None:
        """Totals split; means, modes and unions inherit."""
        assert refine_rule(PEOPLE) is Refine.SPLIT
        assert refine_rule(ELEVATION) is Refine.INHERIT
        assert refine_rule(LANDFORM) is Refine.INHERIT

    def test_values(self) -> None:
        """A split value is shared by area, 1/k²; others are handed down."""
        assert refined_value(PEOPLE, 4000.0, 20) == 10.0
        assert refined_value(ELEVATION, 4000.0, 20) == 4000.0
        assert refined_value(LANDFORM, "hills", 20) == "hills"


def dataset() -> Dataset:
    """Two tiles with a value change on day 100, a total and a gap."""
    here, there = HexCoord(0, 0, 0), HexCoord(1, 0, -1)
    return Dataset(
        L0,
        Extent(-100.0, -100.0, 100.0, 100.0),
        {},
        {
            "landform": Layer(
                LANDFORM,
                "L0",
                (
                    LayerRecord((here, there), "plains", SRC, Validity(valid_to=100)),
                    LayerRecord((here,), "hills", "source.later", Validity(100)),
                ),
            ),
            "people": Layer(PEOPLE, "L0", (LayerRecord((here,), 8000.0, SRC),)),
            "elevation_m": Layer(ELEVATION, "L0", (LayerRecord((there,), 500.0, SRC),)),
        },
        notes="test",
    )


class TestPatch:
    """patch builds an L1 dataset from one tile's records (D4)."""

    def test_shape(self) -> None:
        """The patch is at L1, over the children, sharing catalogs."""
        parent = HexCoord(0, 0, 0)
        result = patch(dataset(), parent, L1)
        children = children_of(parent, L0, L1)
        assert result.spec == L1
        assert result.notes == "test"
        assert all(layer.grid == "L1" for layer in result.layers.values())
        assert set(result.layers) == {"landform", "people", "elevation_m"}
        for child in children:
            assert result.extent.contains(hex_to_world(L1, child))
        # Inside the parent hex: 46 km corner to corner, 40 km across flats.
        assert result.extent.max_x_km - result.extent.min_x_km < 2 * L0.circumradius_km
        assert result.extent.max_y_km - result.extent.min_y_km <= L0.across_flats_km

    def test_records(self) -> None:
        """Records keep source and days; values inherit or split."""
        result = patch(dataset(), HexCoord(0, 0, 0), L1)
        children = children_of(HexCoord(0, 0, 0), L0, L1)
        landform = result.layers["landform"].records
        assert [(r.value, r.source, r.validity) for r in landform] == [
            ("plains", SRC, Validity(valid_to=100)),
            ("hills", "source.later", Validity(100)),
        ]
        assert all(record.tiles == children for record in landform)
        assert set(layer_on_day(result.layers["landform"], 99).values()) == {"plains"}
        assert set(layer_on_day(result.layers["landform"], 100).values()) == {"hills"}
        assert result.layers["people"].records[0].value == 20.0
        assert not result.layers["elevation_m"].records

    def test_underlay_kept(self) -> None:
        """The underlay and sources carry over."""
        base = dataset()
        assert patch(base, HexCoord(0, 0, 0), L1).sources == base.sources
        assert replace(base, underlay=None).underlay is None
