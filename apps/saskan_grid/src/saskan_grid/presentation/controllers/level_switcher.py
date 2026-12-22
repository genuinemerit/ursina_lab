"""
Descend into a tile's patch and ascend back (DD-014 D5–D9).

The rules live in ``presentation.level_state``; this module swaps the Ursina
views: the whole-map grid becomes faded context, the patch's grid and
selection marks take over, and the camera moves.
"""

from collections.abc import Callable
from typing import NamedTuple

from ursina import camera, window

from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.presentation.controllers.camera_controller import CameraController
from saskan_grid.presentation.entities.grid_view import GridView
from saskan_grid.presentation.entities.parent_outline import ParentOutline
from saskan_grid.presentation.entities.selection_view import SelectionView
from saskan_grid.presentation.frame import FrameBuilder
from saskan_grid.presentation.level_state import LevelState, patch_view
from saskan_grid.presentation.style import DisplaySettings


class Level(NamedTuple):
    """One drawn grid level: its frames, grid, selection marks and tiles."""

    frames: FrameBuilder
    grid: GridView
    selection: SelectionView
    tiles: frozenset[HexCoord]


class LevelSwitcher:
    """Keeps the whole map and the patches built so far; shows one at a time."""

    def __init__(
        self,
        base: Level,
        make_patch: Callable[[HexCoord], Level],
        camera_controller: CameraController,
        outline: ParentOutline,
        settings: DisplaySettings,
    ) -> None:
        """Start at the whole map."""
        self.base = base
        self.make_patch = make_patch
        self.camera = camera_controller
        self.outline = outline
        self.settings = settings
        self.state = LevelState()
        # Built on first descend, kept for the session (D9).
        self.patches: dict[HexCoord, Level] = {}
        self._base_view = (camera_controller.start, camera_controller.limits)

    @property
    def active(self) -> Level:
        """The level that is shown and takes the mouse."""
        parent = self.state.parent
        return self.base if parent is None else self.patches[parent]

    def descend(self) -> bool:
        """Show the selected tile's patch; return whether anything changed."""
        parent = self.base.selection.selected
        state = self.state.descend(parent, self.camera.state)
        if state is None or parent is None:
            return False
        if parent not in self.patches:
            self.patches[parent] = self.make_patch(parent)
        self._base_view = (self.camera.start, self.camera.limits)
        _set_shown(self.base, False)
        self.base.grid.enabled = True
        self.base.grid.as_context(True)
        self.state = state
        _set_shown(self.active, True)
        self.outline.show(parent)
        levels = self.settings.levels
        start, limits = patch_view(
            self.base.frames.writer.dataset.spec,
            parent,
            levels,
            self.settings.camera,
            (camera.fov, window.aspect_ratio),
        )
        self.camera.switch(start, limits)
        return True

    def ascend(self) -> bool:
        """Return to the whole map; return whether anything changed."""
        result = self.state.ascend()
        if result is None:
            return False
        state, parent, saved = result
        _set_shown(self.active, False)
        self.outline.hide()
        self.state = state
        self.base.grid.as_context(False)
        _set_shown(self.base, True)
        self.base.selection.select(parent)
        start, limits = self._base_view
        self.camera.switch(start, limits, saved)
        return True


def _set_shown(level: Level, shown: bool) -> None:
    """Show or hide a level's grid and marks; hiding clears its marks."""
    if not shown:
        level.selection.hover(None)
        level.selection.select(None)
    level.grid.enabled = shown
    level.selection.enabled = shown
