"""
Keys switch the layer and step the day; the grid and HUD follow (DD-006 D7).

The rules live in pure modules (``view_state``, ``frame``); this controller
only connects them to Ursina input.
"""

from collections.abc import Callable

from ursina import Entity
from ursina.input_handler import get_combined_key

from saskan_grid.presentation.entities.grid_view import GridView
from saskan_grid.presentation.entities.hud import Hud
from saskan_grid.presentation.frame import FrameBuilder
from saskan_grid.presentation.style import KeySettings
from saskan_grid.presentation.view_state import ViewState


class ViewController(Entity):  # type: ignore[misc]
    """Handles the view keys and redraws the grid and HUD."""

    def __init__(
        self,
        frames: FrameBuilder,
        views: tuple[GridView, Hud],
        keys: KeySettings,
        state: ViewState,
    ) -> None:
        """Bind the keys and draw the first view."""
        super().__init__()
        self.frames = frames
        self.grid, self.hud = views
        self.state = state
        self.actions: dict[str, Callable[[ViewState], ViewState]] = {
            keys.next_layer: ViewState.next_layer,
            keys.previous_layer: ViewState.previous_layer,
            keys.day_forward: ViewState.day_forward,
            keys.day_back: ViewState.day_back,
        }
        self.refresh()

    def input(self, key: str) -> None:
        """Apply the action bound to the key, if any."""
        action = self.actions.get(get_combined_key(key))
        if action is not None:
            self.state = action(self.state)
            self.refresh()

    def refresh(self) -> None:
        """Recolour the grid and rewrite the HUD for the current state."""
        frame = self.frames.build(self.state)
        self.grid.recolor(frame.colors)
        self.hud.show(frame.hud)
