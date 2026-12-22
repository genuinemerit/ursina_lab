"""
Mouse and keys move the camera: zoom, pan, rotate, tilt and reset (DD-009).

The rules live in ``presentation.camera_state``; this controller only reads
Ursina input each frame and applies the new state.
"""

from ursina import Entity, held_keys, mouse, time
from ursina.input_handler import get_combined_key

from saskan_grid.domain.models.grid import WorldPoint
from saskan_grid.presentation.camera.map_camera import apply_camera, ground_under_mouse
from saskan_grid.presentation.camera_state import CameraLimits, CameraState
from saskan_grid.presentation.entities.north_arrow import NorthArrow
from saskan_grid.presentation.style import Action, DisplaySettings


class CameraController(Entity):  # type: ignore[misc]
    """Moves the camera from the wheel, right and middle drags and held keys."""

    def __init__(
        self,
        start: CameraState,
        limits: CameraLimits,
        settings: DisplaySettings,
        arrow: NorthArrow,
    ) -> None:
        """Place the camera at the start view."""
        super().__init__()
        self.start = start
        self.state = start
        self.limits = limits
        self.settings = settings
        self.arrow = arrow
        self._grabbed: WorldPoint | None = None
        self._rotating = False
        self._last_mouse = (0.0, 0.0)
        self.apply()

    def update(self) -> None:
        """Apply held keys and drags, then place the camera."""
        self._keys(time.dt)
        self._drags()
        self.apply()

    def input(self, key: str) -> None:
        """Start and end drags, zoom on the wheel, reset on its key."""
        step = self.settings.camera.zoom_step
        if key in ("scroll up", "scroll down"):
            point = ground_under_mouse() or self.state.target
            factor = 1 / step if key == "scroll up" else step
            self.state = self.state.zoom_about(point, factor, self.limits)
        elif key == "right mouse down":
            self._grabbed = ground_under_mouse()
        elif key == "right mouse up":
            self._grabbed = None
        elif key == "middle mouse down":
            self._rotating = True
            self._last_mouse = (mouse.x, mouse.y)
        elif key == "middle mouse up":
            self._rotating = False
        elif get_combined_key(key) == self.settings.keys[Action.RESET_VIEW]:
            self.state = self.start
        self.apply()

    def switch(
        self, start: CameraState, limits: CameraLimits, state: CameraState | None = None
    ) -> None:
        """
        Move to another map area (DD-014 D7): a new reset view and limits, and
        the camera at state, or at the new start if none is given.
        """
        self.start = start
        self.limits = limits
        self.state = start if state is None else state
        self._grabbed = None
        self._rotating = False
        self.apply()

    def apply(self) -> None:
        """Place Ursina's camera and turn the north arrow."""
        apply_camera(self.state)
        self.arrow.show(self.state.heading_deg)

    def _held(self, plus: Action, minus: Action) -> float:
        keys = self.settings.keys
        return float(held_keys[keys[plus]]) - float(held_keys[keys[minus]])

    def _keys(self, dt: float) -> None:
        camera = self.settings.camera
        right = self._held(Action.PAN_RIGHT, Action.PAN_LEFT)
        up = self._held(Action.PAN_UP, Action.PAN_DOWN)
        if right or up:
            step = camera.pan_speed * self.state.distance_km * dt
            self.state = self.state.pan(right * step, up * step, self.limits)
        zoom = self._held(Action.ZOOM_OUT, Action.ZOOM_IN)
        if zoom:
            factor = camera.zoom_step ** (zoom * camera.zoom_speed * dt)
            self.state = self.state.zoom_about(self.state.target, factor, self.limits)
        turn = self._held(Action.ROTATE_RIGHT, Action.ROTATE_LEFT)
        if turn:
            self.state = self.state.rotated(turn * camera.rotate_speed_deg * dt)
        lean = self._held(Action.TILT_UP, Action.TILT_DOWN)
        if lean:
            self.state = self.state.tilted(
                lean * camera.rotate_speed_deg * dt, self.limits
            )

    def _drags(self) -> None:
        if self._grabbed is not None:
            under = ground_under_mouse()
            if under is not None:
                self.state = self.state.grab(self._grabbed, under, self.limits)
        if self._rotating:
            x, y = mouse.x, mouse.y
            last_x, last_y = self._last_mouse
            degrees = self.settings.camera.drag_rotate_deg
            self.state = self.state.rotated((x - last_x) * degrees).tilted(
                (y - last_y) * degrees, self.limits
            )
            self._last_mouse = (x, y)
