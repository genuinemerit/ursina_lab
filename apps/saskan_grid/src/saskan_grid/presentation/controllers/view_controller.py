"""
Keys switch the layer, step the day, toggle the border overlay, move between
grid levels and quit; the left mouse button selects, measures and collects
tiles. The grid, HUD, overlay, marks and inspector panel follow (DD-006 D7,
DD-007 D8, DD-008 D2, DD-014 D5, DD-015).

The rules live in pure modules (``view_state``, ``frame``, ``picking``,
``measure``, ``collect``, ``inspector_content``); this controller only
connects them to Ursina input.
"""

from collections.abc import Callable, Sequence
from typing import NamedTuple

from ursina import Entity, application, held_keys, mouse, window
from ursina.input_handler import get_combined_key

from saskan_grid.domain.models.grid import WorldPoint
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.presentation.camera.map_camera import ground_under_mouse, mouse_ray
from saskan_grid.presentation.collect import TileCollection, collected_note
from saskan_grid.presentation.controllers.level_switcher import LevelSwitcher
from saskan_grid.presentation.entities.border_view import BorderView
from saskan_grid.presentation.entities.collection_view import CollectionView
from saskan_grid.presentation.entities.help_panel import HelpPanel
from saskan_grid.presentation.entities.hud import Hud
from saskan_grid.presentation.entities.inspector_panel import InspectorPanel
from saskan_grid.presentation.entities.measure_view import MeasureView
from saskan_grid.presentation.frame import context_colors
from saskan_grid.presentation.measure import (
    DragTracker,
    Gesture,
    Measurement,
    ScreenPoint,
    measure_label,
)
from saskan_grid.presentation.picking import pick
from saskan_grid.presentation.style import Action, KeySettings
from saskan_grid.presentation.view_state import ViewState

# Ursina sends mouse buttons without modifiers; Shift is read from held_keys.
BUTTON_DOWN = "left mouse down"
BUTTON_UP = "left mouse up"

ACTIONS: dict[Action, Callable[[ViewState], ViewState]] = {
    Action.NEXT_LAYER: ViewState.next_layer,
    Action.PREVIOUS_LAYER: ViewState.previous_layer,
    Action.DAY_FORWARD: ViewState.day_forward,
    Action.DAY_BACK: ViewState.day_back,
    Action.CYCLE_TILE_OPACITY: ViewState.next_tile_opacity,
}

# Copies collected tiles out of the app; returns a report (DD-015 D14).
Exporter = Callable[[Sequence[HexCoord]], str]


class Views(NamedTuple):
    """The Ursina views the controller drives, besides each level's grid."""

    hud: Hud
    borders: BorderView
    panel: InspectorPanel
    help: HelpPanel
    measure: MeasureView
    collection: CollectionView


class ViewController(Entity):  # type: ignore[misc]
    """Handles view keys and the mouse; redraws whatever they change."""

    # pylint: disable-next=too-many-arguments,too-many-positional-arguments
    def __init__(
        self,
        levels: LevelSwitcher,
        views: Views,
        keys: KeySettings,
        state: ViewState,
        tracker: DragTracker,
        export: Exporter,
    ) -> None:
        """Bind the keys and draw the first view."""
        super().__init__()
        self.levels = levels
        self.views = views
        self.state = state
        self.keys = keys
        self.tracker = tracker
        self.export = export
        self.collection = TileCollection()
        self.measurement: Measurement | None = None
        self.refresh(day_changed=True)

    def update(self) -> None:
        """Outline the tile under the mouse; follow a drag."""
        tile = self.tile_under_mouse()
        self.levels.active.selection.hover(tile)
        if not self.tracker.pressed:
            return
        self.tracker = self.tracker.moved(_screen())
        if self.tracker.gesture is Gesture.MEASURE:
            self.measure_to(ground_under_mouse())
        elif self.tracker.gesture is Gesture.COLLECT:
            self.collect(self.collection.paint(tile))

    def input(self, key: str) -> None:
        """Apply the action bound to the key, if any."""
        if key == BUTTON_DOWN:
            self.press()
            return
        if key == BUTTON_UP:
            self.release()
            return
        action = self.keys.action(get_combined_key(key))
        if action is Action.QUIT:
            application.quit()
        elif action is Action.TOGGLE_BORDERS:
            self.views.borders.toggle()
        elif action is Action.TOGGLE_HELP:
            self.views.help.toggle()
        elif action is Action.CLEAR_SELECTION:
            self.escape()
        elif action is Action.COPY_COLLECTED:
            self.copy_collected()
        elif action is Action.CLEAR_COLLECTED:
            self.collect(self.collection.cleared())
        elif action in (Action.DESCEND, Action.ASCEND):
            switch = (
                self.levels.descend if action is Action.DESCEND else self.levels.ascend
            )
            if switch():
                self.refresh(day_changed=True)
        elif action in ACTIONS:
            previous_day = self.state.day
            self.state = ACTIONS[action](self.state)
            self.refresh(day_changed=self.state.day != previous_day)

    def press(self) -> None:
        """Start a click, drag or Shift gesture (DD-015 D1, D6, D9, D10)."""
        if self.over_panel():
            return
        shift = bool(held_keys["shift"])
        if shift and self.levels.state.in_patch:
            return
        self.tracker = self.tracker.down(_screen(), ground_under_mouse(), shift)
        if shift:
            self.collect(self.collection.begin(self.tile_under_mouse()))

    def release(self) -> None:
        """End the gesture: a click selects; a drag leaves its line."""
        self.tracker, gesture = self.tracker.up()
        if gesture is Gesture.SELECT:
            self.select(self.tile_under_mouse())
        elif gesture is Gesture.COLLECT:
            self.collection = self.collection.end()

    def escape(self) -> None:
        """Clear the measurement first, then the selection (DD-015 D5)."""
        if self.measurement is not None:
            self.measurement = None
            self.views.measure.clear()
        else:
            self.select(None)

    def measure_to(self, end: WorldPoint | None) -> None:
        """Draw the line from the press to the ground point under the mouse."""
        start = self.tracker.anchor
        if start is None or end is None:
            return
        self.measurement = Measurement(start, end)
        active = self.levels.active
        label = measure_label(
            active.frames.writer.glossary,
            self.measurement.distance_km,
            self.measurement.tiles(active.frames.writer.dataset.spec, active.tiles),
        )
        self.views.measure.show(self.measurement, label)

    def collect(self, collection: TileCollection) -> None:
        """Show a changed collection and its count (DD-015 D11, D12)."""
        if collection == self.collection:
            return
        self.collection = collection
        self.views.collection.show(collection.tiles)
        self.refresh(day_changed=False)

    def copy_collected(self) -> None:
        """Copy the collected tiles out of the app (DD-015 D13, D14)."""
        if not self.collection.tiles:
            return
        self.export(self.collection.ordered())
        self.collect(self.collection.marked_copied())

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
        note = collected_note(active.frames.writer.glossary, self.collection)
        frame = active.frames.build(self.state, note)
        active.grid.recolor(frame.colors)
        parent = self.levels.state.parent
        # Collected tiles are whole-map tiles: hidden while in a patch (D10).
        self.views.collection.enabled = parent is None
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


def _screen() -> ScreenPoint:
    """The mouse position in pixels (Ursina UI units times the window height)."""
    height = float(window.size[1])
    return (mouse.x * height, mouse.y * height)
