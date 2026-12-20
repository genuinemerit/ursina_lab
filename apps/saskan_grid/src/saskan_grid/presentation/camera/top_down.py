"""Place the camera straight above the map, north up (DD-006 D9)."""

from ursina import camera, window

from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.presentation.scene import camera_height, extent_centre, padded


def place_top_down(spec: GridSpec, extent: Extent, margin: float) -> None:
    """
    Look straight down at the extent's centre, high enough to see all of it.

    The extent bounds hex centres, so it is padded by one circumradius to fit
    whole hexes.
    """
    area = padded(extent, spec.circumradius_km)
    x, _, z = extent_centre(area)
    camera.position = (
        x,
        camera_height(area, camera.fov, window.aspect_ratio, margin),
        z,
    )
    camera.rotation = (90, 0, 0)
