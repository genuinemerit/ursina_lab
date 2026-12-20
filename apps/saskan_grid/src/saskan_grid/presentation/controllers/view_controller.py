"""
Keys switch the layer, step the day, toggle the border overlay and quit; the
mouse hovers and selects tiles. The grid, HUD, overlay, selection marks and
inspector panel follow (DD-006 D7, DD-007 D8, DD-008 D2).

The rules live in pure modules (``view_state``, ``frame``, ``picking``,
``inspector_content``); this controller only connects them to Ursina input.
"""

from collections.abc import Callable
from typing import NamedTuple

from panda3d.core import Point2, Point3
from ursina import Entity, application, camera, mouse, scene, window
from ursina.input_handler import get_combined_key

from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.presentation.entities.border_view import BorderView
from saskan_grid.presentation.entities.grid_view import GridView
from saskan_grid.presentation.entities.hud import Hud
from saskan_grid.presentation.entities.inspector_panel import InspectorPanel
from saskan_grid.presentation.entities.selection_view import SelectionView
from saskan_grid.presentation.frame import FrameBuilder
from saskan_grid.presentation.picking import pick
from saskan_grid.presentation.style import KeySettings
from saskan_grid.presentation.view_state import ViewState

SELECT_KEY = "left mouse down"


class Views(NamedTuple):
    """The Ursina views the controller drives."""

    grid: GridView
    hud: Hud
    borders: BorderView
    selection: SelectionView
    panel: InspectorPanel


class ViewController(Entity):  # type: ignore[misc]
    """Handles view keys and the mouse; redraws whatever they change."""

    def __init__(
        self,
        frames: FrameBuilder,
        views: Views,
        keys: KeySettings,
        state: ViewState,
    ) -> None:
        """Bind the keys and draw the first view."""
        super().__init__()
        self.frames = frames
        self.views = views
        self.state = state
        self.keys = keys
        self.tile_set = frozenset(frames.tiles)
        self.actions: dict[str, Callable[[ViewState], ViewState]] = {
            keys.next_layer: ViewState.next_layer,
            keys.previous_layer: ViewState.previous_layer,
            keys.day_forward: ViewState.day_forward,
            keys.day_back: ViewState.day_back,
        }
        self.refresh(day_changed=True)

    def update(self) -> None:
        """Outline the tile under the mouse."""
        self.views.selection.hover(self.tile_under_mouse())

    def input(self, key: str) -> None:
        """Apply the action bound to the key, if any."""
        combined = get_combined_key(key)
        if combined == self.keys.quit:
            application.quit()
        elif combined == self.keys.toggle_borders:
            self.views.borders.toggle()
        elif combined == self.keys.clear_selection:
            self.select(None)
        elif key == SELECT_KEY:
            if not self.views.panel.contains(mouse.x, mouse.y):
                self.select(self.tile_under_mouse())
        elif combined in self.actions:
            previous_day = self.state.day
            self.state = self.actions[combined](self.state)
            self.refresh(day_changed=self.state.day != previous_day)

    def select(self, tile: HexCoord | None) -> None:
        """Select a tile (None clears) and show or hide the panel."""
        self.views.selection.select(tile)
        self.inspect()

    def inspect(self) -> None:
        """Show the selected tile on the current day, or hide the panel."""
        tile = self.views.selection.selected
        if tile is None:
            self.views.panel.hide()
        else:
            self.views.panel.show(self.frames.inspector.content(tile, self.state.day))

    def refresh(self, day_changed: bool) -> None:
        """Recolour the grid and rewrite the HUD; redo the overlay on a new day."""
        frame = self.frames.build(self.state)
        self.views.grid.recolor(frame.colors)
        self.views.hud.show(frame.hud)
        if day_changed:
            self.views.borders.show(self.frames.overlay(self.state.day))
            self.inspect()

    def tile_under_mouse(self) -> HexCoord | None:
        """Return the drawn tile under the mouse, or None (also over the panel)."""
        if self.views.panel.contains(mouse.x, mouse.y):
            return None
        # Mouse UI units to lens film units (-1..1), as Ursina's own mouse ray.
        film = Point2(mouse.x * 2 / window.aspect_ratio, mouse.y * 2)
        near, far = Point3(), Point3()
        if not camera.lens.extrude(film, near, far):
            return None
        origin = scene.get_relative_point(camera, near)
        target = scene.get_relative_point(camera, far)
        return pick(
            self.frames.writer.dataset.spec,
            self.tile_set,
            (origin.x, origin.y, origin.z),
            (target.x - origin.x, target.y - origin.y, target.z - origin.z),
        )
