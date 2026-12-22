"""
Which grid level is shown, and how to move between levels (DD-014 D5, D7).

At the whole map (L0) nothing is remembered. Descending into a selected tile
remembers that tile, the **parent**, and the camera as it was, so ascending
can restore both. Nothing here imports Ursina.
"""

from dataclasses import dataclass

from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.services.layout import hex_to_world
from saskan_grid.presentation.camera_state import CameraLimits, CameraState
from saskan_grid.presentation.style import CameraSettings, LevelSettings


@dataclass(frozen=True, slots=True)
class LevelState:
    """
    The level shown: the whole map, or one tile's patch.

    Attributes:
        parent: The tile whose patch is shown, or None at the whole map.
        saved_camera: The camera before descending, or None at the whole map.

    Raises:
        ValueError: If only one of parent and saved_camera is set.
    """

    parent: HexCoord | None = None
    saved_camera: CameraState | None = None

    def __post_init__(self) -> None:
        """Check that parent and saved_camera come together."""
        if (self.parent is None) != (self.saved_camera is None):
            raise ValueError("a patch needs both its parent and the saved camera")

    @property
    def in_patch(self) -> bool:
        """Whether a patch is shown."""
        return self.parent is not None

    def descend(
        self, selected: HexCoord | None, camera: CameraState
    ) -> "LevelState | None":
        """
        Return the state showing the selected tile's patch.

        None means nothing happens: no tile is selected, or a patch is
        already shown (only one level down exists so far).
        """
        if selected is None or self.in_patch:
            return None
        return LevelState(selected, camera)

    def ascend(self) -> tuple["LevelState", HexCoord, CameraState] | None:
        """
        Return the whole-map state, the tile to select and the camera to restore.

        None means nothing happens: the whole map is already shown.
        """
        if self.parent is None or self.saved_camera is None:
            return None
        return LevelState(), self.parent, self.saved_camera


def patch_view(
    parent_spec: GridSpec,
    parent: HexCoord,
    levels: LevelSettings,
    camera: CameraSettings,
    lens: tuple[float, float],
) -> tuple[CameraState, CameraLimits]:
    """
    Return the camera framing a patch, and its limits there (D7).

    The view is a square ``view_widths`` parent tiles across, centred on the
    parent, straight down and north up. The camera may roam that square,
    come as close as ``min_distance_km`` and back off as far as the camera
    settings allow from the framed distance.

    Args:
        parent_spec: The level of the parent tile.
        parent: The tile the patch belongs to.
        levels: Level settings.
        camera: Camera settings.
        lens: Horizontal field of view in degrees, and window aspect ratio.
    """
    centre = hex_to_world(parent_spec, parent)
    half = levels.view_widths * parent_spec.across_flats_km / 2
    area = Extent(
        centre.x_km - half, centre.y_km - half, centre.x_km + half, centre.y_km + half
    )
    fov, aspect = lens
    start = CameraState.fitted(area, fov, aspect, 1.0)
    limits = CameraLimits(
        min_distance_km=min(levels.min_distance_km, start.distance_km),
        max_distance_km=start.distance_km * camera.max_distance,
        max_tilt_deg=camera.max_tilt_deg,
        area=area,
    )
    return start, limits
