"""Fixtures shared by several test modules: layer definitions and strategies."""

from hypothesis import strategies as st

from saskan_grid.domain.models import (
    Aggregate,
    Category,
    HexCoord,
    LayerDef,
    Unit,
    ValueKind,
)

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
POLITY = LayerDef(
    "polity", Category.POLITICAL, ValueKind.REF, Aggregate.MODE, catalog="polities"
)
CLAIMS = LayerDef(
    "claims", Category.POLITICAL, ValueKind.REFS, Aggregate.UNION, catalog="polities"
)


@st.composite
def hexes(draw: st.DrawFn) -> HexCoord:
    """Strategy for arbitrary hex coordinates."""
    q = draw(st.integers(min_value=-500, max_value=500))
    r = draw(st.integers(min_value=-500, max_value=500))
    return HexCoord.from_axial(q, r)
