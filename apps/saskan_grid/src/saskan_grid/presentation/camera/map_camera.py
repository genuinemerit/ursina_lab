"""
Ursina's camera, placed from a ``CameraState`` (DD-009 D1, D8).

The rules live in ``presentation.camera_state``; this module only applies a
state to Ursina's camera, and casts the mouse ray that picking, zooming and
grabbing share (DD-008 D1).
"""

from panda3d.core import Point2, Point3
from ursina import camera, mouse, scene, window

from saskan_grid.domain.models.grid import WorldPoint
from saskan_grid.presentation.camera_state import CameraState
from saskan_grid.presentation.picking import ground_hit
from saskan_grid.presentation.scene import Vec3

# Clip planes as fractions and multiples of the distance to the target.
NEAR_FRACTION = 0.01
FAR_MULTIPLE = 10.0


def apply_camera(state: CameraState) -> None:
    """Place Ursina's camera as the state says, with clip planes to suit."""
    position, rotation = state.pose()
    camera.position = position
    camera.rotation = rotation
    camera.clip_plane_near = state.distance_km * NEAR_FRACTION
    camera.clip_plane_far = state.distance_km * FAR_MULTIPLE


def mouse_ray() -> tuple[Vec3, Vec3] | None:
    """Return the scene ray (origin, direction) through the mouse, if any."""
    # Mouse UI units to lens film units (-1..1), as Ursina's own mouse ray.
    film = Point2(mouse.x * 2 / window.aspect_ratio, mouse.y * 2)
    near, far = Point3(), Point3()
    if not camera.lens.extrude(film, near, far):
        return None
    origin = scene.get_relative_point(camera, near)
    target = scene.get_relative_point(camera, far)
    return (
        (origin.x, origin.y, origin.z),
        (target.x - origin.x, target.y - origin.y, target.z - origin.z),
    )


def screen_point(point: WorldPoint) -> tuple[float, float] | None:
    """
    Return where a ground point shows in Ursina UI units (window 1 high,
    origin at the centre), or None if it is behind the camera or off the lens.
    """
    in_camera = camera.get_relative_point(scene, Point3(point.x_km, 0.0, point.y_km))
    film = Point2()
    if not camera.lens.project(in_camera, film):
        return None
    return (film.x * window.aspect_ratio / 2, film.y / 2)


def ground_under_mouse() -> WorldPoint | None:
    """Return the map-plane point under the mouse, if the ray meets it."""
    ray = mouse_ray()
    return None if ray is None else ground_hit(*ray)
