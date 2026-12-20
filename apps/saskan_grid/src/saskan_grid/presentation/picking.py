"""
Which tile is under the mouse (DD-008 D1).

The Ursina side turns the mouse position into a ray through the camera lens;
these functions intersect it with the map plane (scene y = 0) and find the
tile. Nothing here imports Ursina.
"""

from collections.abc import Collection

from saskan_grid.domain.models.grid import GridSpec, WorldPoint
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.services.layout import world_to_hex
from saskan_grid.presentation.scene import Vec3

# Rays closer than this to parallel with the map never reach it.
_MIN_DIRECTION_Y = 1e-9


def ground_hit(origin: Vec3, direction: Vec3) -> WorldPoint | None:
    """
    Return where a scene ray meets the map plane, or None if it never does.

    Args:
        origin: Ray start in scene units.
        direction: Ray direction in scene units (need not be unit length).
    """
    origin_x, origin_y, origin_z = origin
    step_x, step_y, step_z = direction
    if abs(step_y) < _MIN_DIRECTION_Y:
        return None
    distance = -origin_y / step_y
    if distance < 0:
        return None
    return WorldPoint(origin_x + distance * step_x, origin_z + distance * step_z)


def pick(
    spec: GridSpec, tiles: Collection[HexCoord], origin: Vec3, direction: Vec3
) -> HexCoord | None:
    """Return the drawn tile under the ray, or None."""
    point = ground_hit(origin, direction)
    if point is None:
        return None
    tile = world_to_hex(spec, point)
    return tile if tile in tiles else None
