"""
Where the camera is and how it moves (DD-009 D1–D6).

The camera orbits a ground point, the **target**, which is always at the
centre of the screen. ``heading_deg`` is the compass direction the top of the
screen faces (0 = north up); ``tilt_deg`` is how far the view leans from
straight down (0 = straight down). Every move returns a new state; nothing
here imports Ursina.
"""

import math
from dataclasses import dataclass, replace

from saskan_grid.domain.models.grid import Extent, WorldPoint
from saskan_grid.presentation.scene import (
    Vec3,
    camera_height,
    extent_centre,
    scene_point,
)
from saskan_grid.presentation.style import CameraSettings


@dataclass(frozen=True, slots=True)
class CameraLimits:
    """
    How far the camera may go (D5).

    Attributes:
        min_distance_km: Closest approach to the target.
        max_distance_km: Farthest distance from the target.
        max_tilt_deg: Most tilt from straight down.
        area: The target stays inside this rectangle.
    """

    min_distance_km: float
    max_distance_km: float
    max_tilt_deg: float
    area: Extent


@dataclass(frozen=True, slots=True)
class CameraState:
    """
    An orbit camera: target, distance, heading and tilt.

    Attributes:
        target: The ground point at the screen's centre.
        distance_km: Distance from the camera to the target.
        heading_deg: Compass direction of the screen's top, clockwise from north.
        tilt_deg: Lean away from straight down.
    """

    target: WorldPoint
    distance_km: float
    heading_deg: float = 0.0
    tilt_deg: float = 0.0

    @classmethod
    def fitted(
        cls, area: Extent, horizontal_fov: float, aspect: float, margin: float
    ) -> "CameraState":
        """Return the start view: the whole area, straight down, north up."""
        x, _, z = extent_centre(area)
        return cls(
            WorldPoint(x, z), camera_height(area, horizontal_fov, aspect, margin)
        )

    def forward(self) -> Vec3:
        """Return the unit direction the camera looks in, in scene axes."""
        pitch = math.radians(90.0 - self.tilt_deg)
        heading = math.radians(self.heading_deg)
        return (
            math.sin(heading) * math.cos(pitch),
            -math.sin(pitch),
            math.cos(heading) * math.cos(pitch),
        )

    def pose(self) -> tuple[Vec3, Vec3]:
        """
        Return the camera's scene position and Ursina rotation.

        Ursina's rotation ``(pitch, heading, 0)`` looks along ``forward()``:
        pitch 90 looks straight down, and the heading turns it clockwise.
        """
        tx, ty, tz = scene_point(self.target)
        fx, fy, fz = self.forward()
        d = self.distance_km
        position = (tx - fx * d, ty - fy * d, tz - fz * d)
        return position, (90.0 - self.tilt_deg, self.heading_deg, 0.0)

    def zoom_about(
        self, point: WorldPoint, factor: float, limits: CameraLimits
    ) -> "CameraState":
        """
        Scale the distance by factor, keeping point at the same screen spot (D2).

        Scaling the camera about a ground point keeps that point on the same
        ray from the camera. The factor is first limited so the distance stays
        within limits, which keeps this exact at the limits too.
        """
        distance = _clamp(
            self.distance_km * factor,
            limits.min_distance_km,
            limits.max_distance_km,
        )
        scale = distance / self.distance_km
        target = WorldPoint(
            point.x_km + (self.target.x_km - point.x_km) * scale,
            point.y_km + (self.target.y_km - point.y_km) * scale,
        )
        return replace(self, target=target, distance_km=distance).clamped(limits)

    def pan(self, right_km: float, up_km: float, limits: CameraLimits) -> "CameraState":
        """Move the target along the screen's right and up directions (D3)."""
        heading = math.radians(self.heading_deg)
        east = right_km * math.cos(heading) + up_km * math.sin(heading)
        north = -right_km * math.sin(heading) + up_km * math.cos(heading)
        return self.moved(east, north, limits)

    def grab(
        self, grabbed: WorldPoint, under_cursor: WorldPoint, limits: CameraLimits
    ) -> "CameraState":
        """Move so the grabbed ground point comes back under the cursor (D3)."""
        return self.moved(
            grabbed.x_km - under_cursor.x_km,
            grabbed.y_km - under_cursor.y_km,
            limits,
        )

    def moved(
        self, east_km: float, north_km: float, limits: CameraLimits
    ) -> "CameraState":
        """Move the target by a world offset."""
        target = WorldPoint(self.target.x_km + east_km, self.target.y_km + north_km)
        return replace(self, target=target).clamped(limits)

    def rotated(self, degrees: float) -> "CameraState":
        """Turn the heading clockwise by degrees, around the target (D4)."""
        return replace(self, heading_deg=(self.heading_deg + degrees) % 360.0)

    def tilted(self, degrees: float, limits: CameraLimits) -> "CameraState":
        """Lean further from straight down by degrees, around the target (D4)."""
        return replace(self, tilt_deg=self.tilt_deg + degrees).clamped(limits)

    def clamped(self, limits: CameraLimits) -> "CameraState":
        """Return the state brought within limits (D5)."""
        area = limits.area
        return replace(
            self,
            target=WorldPoint(
                _clamp(self.target.x_km, area.min_x_km, area.max_x_km),
                _clamp(self.target.y_km, area.min_y_km, area.max_y_km),
            ),
            distance_km=_clamp(
                self.distance_km, limits.min_distance_km, limits.max_distance_km
            ),
            tilt_deg=_clamp(self.tilt_deg, 0.0, limits.max_tilt_deg),
        )


def camera_limits(
    settings: CameraSettings, fitted: CameraState, area: Extent
) -> CameraLimits:
    """Return the limits for a map whose start view is fitted."""
    return CameraLimits(
        min_distance_km=min(settings.min_distance_km, fitted.distance_km),
        max_distance_km=fitted.distance_km * settings.max_distance,
        max_tilt_deg=settings.max_tilt_deg,
        area=area,
    )


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))
