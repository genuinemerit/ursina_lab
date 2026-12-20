"""Tests for the orbit camera state (DD-009 D1–D6)."""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st

from saskan_grid.domain.models import Extent, WorldPoint
from saskan_grid.presentation.camera_state import (
    CameraLimits,
    CameraState,
    camera_limits,
)
from saskan_grid.presentation.scene import Vec3, camera_height
from saskan_grid.presentation.style import CameraSettings

AREA = Extent(-500.0, -400.0, 500.0, 400.0)
LIMITS = CameraLimits(10.0, 5000.0, 60.0, AREA)
SETTINGS = CameraSettings(1.2, 8.0, 60.0, 2.0, 60.0, 0.8, 60.0, 180.0)


def direction_to(state: CameraState, point: WorldPoint) -> Vec3:
    """The unit direction from the camera to a ground point."""
    (cx, cy, cz), _ = state.pose()
    dx, dy, dz = point.x_km - cx, -cy, point.y_km - cz
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    return (dx / length, dy / length, dz / length)


class TestPose:
    """Where the camera sits and how it is turned."""

    def test_fitted(self) -> None:
        """The start view looks straight down at the area's centre, as DD-006."""
        state = CameraState.fitted(AREA, 90.0, 1.6, 1.1)
        assert state.target == WorldPoint(0.0, 0.0)
        assert state.distance_km == camera_height(AREA, 90.0, 1.6, 1.1)
        position, rotation = state.pose()
        assert position == pytest.approx((0.0, state.distance_km, 0.0))
        assert rotation == (90.0, 0.0, 0.0)

    @pytest.mark.parametrize(
        ("heading", "tilt", "forward"),
        [
            (0.0, 0.0, (0.0, -1.0, 0.0)),
            (0.0, 30.0, (0.0, -0.866, 0.5)),
            (90.0, 30.0, (0.5, -0.866, 0.0)),
            (30.0, 30.0, (0.25, -0.866, 0.433)),
        ],
    )
    def test_forward_matches_ursina(
        self, heading: float, tilt: float, forward: Vec3
    ) -> None:
        """forward() equals camera.forward as measured in Ursina for the rotation."""
        state = CameraState(WorldPoint(0, 0), 100.0, heading, tilt)
        assert state.forward() == pytest.approx(forward, abs=1e-3)
        assert state.pose()[1] == (90.0 - tilt, heading, 0.0)

    def test_target_ahead(self) -> None:
        """The target lies distance_km along forward from the camera."""
        state = CameraState(WorldPoint(30, -20), 250.0, 45.0, 40.0)
        (cx, cy, cz), _ = state.pose()
        fx, fy, fz = state.forward()
        assert (cx + fx * 250, cy + fy * 250, cz + fz * 250) == pytest.approx(
            (30.0, 0.0, -20.0)
        )


class TestMoves:
    """Zoom, pan, grab, rotate, tilt and limits."""

    @given(
        px=st.floats(-300, 300),
        py=st.floats(-300, 300),
        factor=st.floats(0.5, 2.0),
        heading=st.floats(0, 360),
        tilt=st.floats(0, 60),
    )
    def test_zoom_keeps_point_on_its_ray(
        self, px: float, py: float, factor: float, heading: float, tilt: float
    ) -> None:
        """The zoom point stays under the cursor: same direction from the camera."""
        state = CameraState(WorldPoint(0, 0), 800.0, heading, tilt)
        point = WorldPoint(px, py)
        zoomed = state.zoom_about(point, factor, LIMITS)
        assert zoomed.distance_km == pytest.approx(800.0 * factor)
        assert direction_to(zoomed, point) == pytest.approx(
            direction_to(state, point), abs=1e-9
        )

    def test_zoom_limits(self) -> None:
        """Distance stops at the limits, and the point still stays put."""
        state = CameraState(WorldPoint(0, 0), 20.0)
        point = WorldPoint(5, 5)
        zoomed = state.zoom_about(point, 0.1, LIMITS)
        assert zoomed.distance_km == 10.0
        assert direction_to(zoomed, point) == pytest.approx(direction_to(state, point))
        assert state.zoom_about(point, 1000.0, LIMITS).distance_km == 5000.0

    @pytest.mark.parametrize(
        ("heading", "east", "north"), [(0.0, 0.0, 10.0), (90.0, 10.0, 0.0)]
    )
    def test_pan_turns_with_heading(
        self, heading: float, east: float, north: float
    ) -> None:
        """Panning up moves toward the screen's top, whichever way it faces."""
        moved = CameraState(WorldPoint(0, 0), 100.0, heading).pan(0, 10, LIMITS)
        assert moved.target.x_km == pytest.approx(east)
        assert moved.target.y_km == pytest.approx(north)
        right = CameraState(WorldPoint(0, 0), 100.0, 90.0).pan(10, 0, LIMITS)
        assert right.target.y_km == pytest.approx(-10.0)

    def test_grab(self) -> None:
        """The grabbed point comes back under the cursor."""
        state = CameraState(WorldPoint(0, 0), 100.0)
        moved = state.grab(WorldPoint(10, 10), WorldPoint(4, 13), LIMITS)
        assert moved.target == WorldPoint(6, -3)

    def test_target_stays_in_area(self) -> None:
        """The target cannot leave the area."""
        moved = CameraState(WorldPoint(0, 0), 100.0).moved(9000, -9000, LIMITS)
        assert moved.target == WorldPoint(500, -400)

    def test_rotate_and_tilt(self) -> None:
        """Heading wraps around; tilt stops at 0 and the limit."""
        state = CameraState(WorldPoint(0, 0), 100.0, 350.0)
        assert state.rotated(20).heading_deg == pytest.approx(10.0)
        assert state.tilted(90, LIMITS).tilt_deg == 60.0
        assert state.tilted(-10, LIMITS).tilt_deg == 0.0

    def test_camera_limits(self) -> None:
        """Limits come from the settings and the fitted view."""
        fitted = CameraState(WorldPoint(0, 0), 1000.0)
        limits = camera_limits(SETTINGS, fitted, AREA)
        assert limits == CameraLimits(60.0, 2000.0, 60.0, AREA)
        tiny = camera_limits(SETTINGS, CameraState(WorldPoint(0, 0), 40.0), AREA)
        assert tiny.min_distance_km == 40.0
