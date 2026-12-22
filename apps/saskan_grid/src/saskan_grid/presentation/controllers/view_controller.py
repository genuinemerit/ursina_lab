"""
Keys switch the layer, step the day, toggle the border overlay, move between
grid levels and quit; the mouse hovers and selects tiles. The grid, HUD,
overlay, selection marks and inspector panel follow (DD-006 D7, DD-007 D8,
DD-008 D2, DD-014 D5).

The rules live in pure modules (``view_state``, ``frame``, ``picking``,
``inspector_content``); this controller only connects them to Ursina input.
"""

from collections.abc import Callable
from typing import NamedTuple

from ursina import Entity, application, mouse
from ursina.input_handler import get_combined_key

from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.presentation.camera.map_camera import mouse_ray
from saskan_grid.presentation.controllers.level_switcher import LevelSwitcher
from saskan_grid.presentation.entities.border_view import BorderView
from saskan_grid.presentation.entities.help_panel import HelpPanel
from saskan_grid.presentation.entities.hud import Hud
from saskan_grid.presentation.entities.inspector_panel import InspectorPanel
from saskan_grid.presentation.frame import context_colors
from saskan_grid.presentation.picking import pick
from saskan_grid.presentation.style import Action, KeySettings
from saskan_grid.presentation.view_state import ViewState

SELECT_KEY = "left mouse down"


class Views(NamedTuple):
    """The Ursina views the controller drives, besides each level's grid."""

    hud: Hud
    borders: BorderView
    panel: InspectorPanel
    help: HelpPanel


class ViewController(Entity):  # type: ignore[misc]
    """Handles view keys and the mouse; redraws whatever they change."""

    def __init__(
        self,
        levels: LevelSwitcher,
        views: Views,
        keys: KeySettings,
        state: ViewState,
    ) -> None:
        """Bind the keys and draw the first view."""
        super().__init__()
        self.levels = levels
        self.views = views
        self.state = state
        self.keys = keys
        self.actions: dict[Action, Callable[[ViewState], ViewState]] = {
            Action.NEXT_LAYER: ViewState.next_layer,
            Action.PREVIOUS_LAYER: ViewState.previous_layer,
            Action.DAY_FORWARD: ViewState.day_forward,
            Action.DAY_BACK: ViewState.day_back,
            Action.CYCLE_TILE_OPACITY: ViewState.next_tile_opacity,
        }
        self.refresh(day_changed=True)

    def update(self) -> None:
        """Outline the tile under the mouse."""
        self.levels.active.selection.hover(self.tile_under_mouse())

    def input(self, key: str) -> None:
        """Apply the action bound to the key, if any."""
        action = self.keys.action(get_combined_key(key))
        if action is Action.QUIT:
            application.quit()
        elif action is Action.TOGGLE_BORDERS:
            self.views.borders.toggle()
        elif action is Action.TOGGLE_HELP:
            self.views.help.toggle()
        elif action is Action.CLEAR_SELECTION:
            self.select(None)
        elif action is Action.DESCEND:
            if self.levels.descend():
                self.refresh(day_changed=True)
        elif action is Action.ASCEND:
            if self.levels.ascend():
                self.refresh(day_changed=True)
        elif key == SELECT_KEY:
            if not self.over_panel():
                self.select(self.tile_under_mouse())
        elif action in self.actions:
            previous_day = self.state.day
            self.state = self.actions[action](self.state)
            self.refresh(day_changed=self.state.day != previous_day)

    def select(self, tile: HexCoord | None) -> None:
        """Select a tile (None clears) and show or hide the panel."""
        self.levels.active.selection.select(tile)
        self.inspect()

    def inspect(self) -> None:
        """Show the selected tile on the current day, or hide the panel."""
        active = self.levels.active
        tile = active.selection.selected
        if tile is None:
            self.views.panel.hide()
        else:
            self.views.panel.show(active.frames.inspector.content(tile, self.state.day))

    def refresh(self, day_changed: bool) -> None:
        """
        Recolour the grid (and the faded context around a patch) and rewrite
        the HUD; redo the overlay and inspector on a new day or level.
        """
        active = self.levels.active
        frame = active.frames.build(self.state)
        active.grid.recolor(frame.colors)
        parent = self.levels.state.parent
        if parent is not None:
            base = self.levels.base
            context = base.frames.build(self.state)
            base.grid.recolor(
                context_colors(
                    context.colors,
                    base.frames.tiles,
                    parent,
                    self.levels.settings.levels.context_opacity,
                )
            )
        self.views.hud.show(frame.hud)
        if day_changed:
            self.views.borders.show(active.frames.overlay(self.state.day))
            self.inspect()

    def over_panel(self) -> bool:
        """Whether the mouse is over the inspector or help panel."""
        x, y = mouse.x, mouse.y
        return self.views.panel.contains(x, y) or self.views.help.contains(x, y)

    def tile_under_mouse(self) -> HexCoord | None:
        """Return the drawn tile under the mouse, or None (also over a panel)."""
        if self.over_panel():
            return None
        ray = mouse_ray()
        if ray is None:
            return None
        active = self.levels.active
        return pick(active.frames.writer.dataset.spec, active.tiles, *ray)
