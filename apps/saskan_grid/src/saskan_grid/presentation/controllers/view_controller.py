"""
Keys switch the layer, step the day, toggle the border overlay and quit; the
grid, HUD and overlay follow (DD-006 D7, DD-007 D8).

The rules live in pure modules (``view_state``, ``frame``); this controller
only connects them to Ursina input.
"""

from collections.abc import Callable

from ursina import Entity, application
from ursina.input_handler import get_combined_key

from saskan_grid.presentation.entities.border_view import BorderView
from saskan_grid.presentation.entities.grid_view import GridView
from saskan_grid.presentation.entities.hud import Hud
from saskan_grid.presentation.frame import FrameBuilder
from saskan_grid.presentation.style import KeySettings
from saskan_grid.presentation.view_state import ViewState


class ViewController(Entity):  # type: ignore[misc]
    """Handles the view keys and redraws the grid, HUD and overlay."""

    def __init__(
        self,
        frames: FrameBuilder,
        views: tuple[GridView, Hud, BorderView],
        keys: KeySettings,
        state: ViewState,
    ) -> None:
        """Bind the keys and draw the first view."""
        super().__init__()
        self.frames = frames
        self.grid, self.hud, self.borders = views
        self.state = state
        self.keys = keys
        self.actions: dict[str, Callable[[ViewState], ViewState]] = {
            keys.next_layer: ViewState.next_layer,
            keys.previous_layer: ViewState.previous_layer,
            keys.day_forward: ViewState.day_forward,
            keys.day_back: ViewState.day_back,
        }
        self.refresh(day_changed=True)

    def input(self, key: str) -> None:
        """Apply the action bound to the key, if any."""
        combined = get_combined_key(key)
        if combined == self.keys.quit:
            application.quit()
        elif combined == self.keys.toggle_borders:
            self.borders.toggle()
        elif combined in self.actions:
            previous_day = self.state.day
            self.state = self.actions[combined](self.state)
            self.refresh(day_changed=self.state.day != previous_day)

    def refresh(self, day_changed: bool) -> None:
        """Recolour the grid and rewrite the HUD; redo the overlay on a new day."""
        frame = self.frames.build(self.state)
        self.grid.recolor(frame.colors)
        self.hud.show(frame.hud)
        if day_changed:
            self.borders.show(self.frames.overlay(self.state.day))
