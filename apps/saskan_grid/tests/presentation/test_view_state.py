"""Tests for the view state: layer cycling and day stepping."""

import pytest

from saskan_grid.presentation.view_state import ViewState

LAYERS = ("surface", "landform", "polity")


class TestViewState:
    """Stepping through layers and days."""

    def test_start(self) -> None:
        """The named layer is shown."""
        state = ViewState.start(LAYERS, "landform", 0, 100)
        assert state.layer == "landform"
        assert state.index == 1

    def test_layers_wrap(self) -> None:
        """Next and previous wrap around at both ends."""
        state = ViewState.start(LAYERS, "polity", 0, 100)
        assert state.next_layer().layer == "surface"
        assert state.next_layer().previous_layer().layer == "polity"
        assert ViewState.start(LAYERS, "surface", 0, 1).previous_layer().layer == (
            "polity"
        )

    def test_days(self) -> None:
        """Days step by day_step, and may go negative."""
        state = ViewState.start(LAYERS, "surface", 0, 100)
        assert state.day_forward().day_forward().day == 200
        assert state.day_back().day == -100

    def test_unknown_layer(self) -> None:
        """The starting layer must be in the list."""
        with pytest.raises(ValueError, match="not in the dataset"):
            ViewState.start(LAYERS, "biome", 0, 100)

    @pytest.mark.parametrize(
        ("layers", "index", "step", "message"),
        [
            ((), 0, 1, "no layers"),
            (LAYERS, 3, 1, "out of range"),
            (LAYERS, -1, 1, "out of range"),
            (LAYERS, 0, 0, "must be positive"),
        ],
    )
    def test_invalid(
        self, layers: tuple[str, ...], index: int, step: int, message: str
    ) -> None:
        """Fields are checked."""
        with pytest.raises(ValueError, match=message):
            ViewState(layers, index, 0, step)


class TestTileOpacity:
    """Stepping the tile opacity (DD-010 D6)."""

    def test_cycle(self) -> None:
        """Opacities step in order and wrap; the first is used at start."""
        state = ViewState.start(LAYERS, "surface", 0, 100)
        assert state.tile_opacity == 1.0
        assert state.next_tile_opacity().tile_opacity == 1.0
        stepped = state.with_tile_opacities([1.0, 0.5, 0.0])
        assert stepped.next_tile_opacity().tile_opacity == 0.5
        assert stepped.next_tile_opacity().next_tile_opacity().tile_opacity == 0.0
        assert (
            stepped.next_tile_opacity().with_tile_opacities([0.3]).tile_opacity == 0.3
        )
        wrapped = stepped.next_tile_opacity().next_tile_opacity().next_tile_opacity()
        assert wrapped.tile_opacity == 1.0

    @pytest.mark.parametrize(
        ("steps", "index", "message"),
        [
            ((), 0, "no tile opacity steps"),
            ((1.0, 1.5), 0, r"must be in \[0, 1\]"),
            ((1.0,), 1, "opacity index 1 is out of range"),
        ],
    )
    def test_invalid(self, steps: tuple[float, ...], index: int, message: str) -> None:
        """Steps and index are checked."""
        with pytest.raises(ValueError, match=message):
            ViewState(LAYERS, 0, 0, 1, steps, index)
