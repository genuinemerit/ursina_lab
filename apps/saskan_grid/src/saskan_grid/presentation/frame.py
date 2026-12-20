"""
One frame of the view: tile colours and HUD text for a layer on a day.

The controller calls :func:`build_frame` after every key press. Nothing here
imports Ursina.
"""

from dataclasses import dataclass

from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.services.timeline import layer_on_day
from saskan_grid.presentation.coloring import Colorer
from saskan_grid.presentation.hud_content import HudContent, HudWriter
from saskan_grid.presentation.style import DisplaySettings, Rgba
from saskan_grid.presentation.view_state import ViewState


@dataclass(frozen=True, slots=True)
class Frame:
    """Tile colours, in tile order, and the HUD text."""

    colors: tuple[Rgba, ...]
    hud: HudContent


@dataclass(frozen=True, slots=True)
class FrameBuilder:
    """
    Builds frames for one dataset's tiles.

    Attributes:
        writer: HUD text writer; it holds the dataset and glossary.
        tiles: The tiles drawn, in mesh order.
        settings: Display settings.
    """

    writer: HudWriter
    tiles: tuple[HexCoord, ...]
    settings: DisplaySettings

    def build(self, state: ViewState) -> Frame:
        """Return the colours and HUD text for the state's layer and day."""
        layer = self.writer.dataset.layers[state.layer]
        values = layer_on_day(layer, state.day)
        colorer = Colorer(layer.definition, values, self.settings.style(state.layer))
        no_data = self.settings.palette.no_data
        colors: list[Rgba] = []
        missing = False
        for tile in self.tiles:
            value = values.get(tile)
            color = None if value is None else colorer.value_color(value)
            missing = missing or color is None
            colors.append(no_data if color is None else color)
        hud = self.writer.content(colorer, state.day, no_data if missing else None)
        return Frame(tuple(colors), hud)
