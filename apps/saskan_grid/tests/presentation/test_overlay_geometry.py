"""Tests for border and hatch geometry (DD-007)."""

import math

import pytest

from saskan_grid.domain.models import Direction, GridSpec, HexCoord
from saskan_grid.domain.services import (
    edge_corners,
    edge_of,
    hex_to_world,
    in_range,
    tile_edges,
)
from saskan_grid.domain.services.layout import corner_to_world
from saskan_grid.presentation.scene import MeshData, edge_mesh, hatch_mesh

SPEC = GridSpec("L0", 40.0)
SIDE = SPEC.circumradius_km
ORIGIN = HexCoord(0, 0, 0)


def lengths(mesh: MeshData) -> list[float]:
    """Length of every segment."""
    return [math.dist(mesh.vertices[a], mesh.vertices[b]) for a, b in mesh.indices]


class TestEdgeMesh:
    """Solid and dashed edges."""

    def test_solid(self) -> None:
        """One segment per edge, corner to corner."""
        edges = tile_edges(ORIGIN)
        mesh = edge_mesh(SPEC, edges)
        assert len(mesh.indices) == 6
        assert lengths(mesh) == pytest.approx([SIDE] * 6)
        start, end = edge_corners(edges[0])
        first = corner_to_world(SPEC, start)
        assert mesh.vertices[0] == pytest.approx((first.x_km, 0.0, first.y_km))
        last = corner_to_world(SPEC, end)
        assert mesh.vertices[1] == pytest.approx((last.x_km, 0.0, last.y_km))

    def test_dashed(self) -> None:
        """Dashes of dash_km, gaps of gap_km, the last cut at the corner."""
        mesh = edge_mesh(SPEC, [edge_of(ORIGIN, Direction.N)], (6.0, 4.0))
        # SIDE = 23.09 km: dashes at 0-6, 10-16, 20-23.09.
        assert lengths(mesh) == pytest.approx([6.0, 6.0, SIDE - 20.0])
        gap = math.dist(mesh.vertices[1], mesh.vertices[2])
        assert gap == pytest.approx(4.0)

    def test_dash_longer_than_edge(self) -> None:
        """A dash longer than the edge is the whole edge."""
        mesh = edge_mesh(SPEC, [edge_of(ORIGIN, Direction.N)], (100.0, 1.0))
        assert lengths(mesh) == pytest.approx([SIDE])

    def test_empty(self) -> None:
        """No edges, no segments."""
        assert edge_mesh(SPEC, []) == MeshData((), ())


class TestHatchMesh:
    """45° hatching cut to each hex."""

    def test_lines_inside_hex_at_45_degrees(self) -> None:
        """Every line is at 45°, inside the hex, on the global family."""
        mesh = hatch_mesh(SPEC, [ORIGIN], 6.0)
        assert mesh.indices
        centre = hex_to_world(SPEC, ORIGIN)
        for a, b in mesh.indices:
            (x1, _, y1), (x2, _, y2) = mesh.vertices[a], mesh.vertices[b]
            assert x2 - x1 == pytest.approx(y2 - y1)
            offset = (x1 - y1) / 6.0
            assert offset == pytest.approx(round(offset))
            for x, y in ((x1, y1), (x2, y2)):
                assert math.dist((x, y), (centre.x_km, centre.y_km)) <= SIDE + 1e-9

    def test_spacing(self) -> None:
        """Lines across one hex: about its width along the normal / spacing."""
        coarse = hatch_mesh(SPEC, [ORIGIN], 10.0)
        fine = hatch_mesh(SPEC, [ORIGIN], 5.0)
        assert len(fine.indices) > len(coarse.indices) > 0

    def test_continuous_across_tiles(self) -> None:
        """A line leaving one hex starts again at the same point in the next."""
        mesh = hatch_mesh(SPEC, list(in_range(ORIGIN, 1)), 6.0)
        ends = [
            (round(v[0], 6), round(v[2], 6))
            for segment in mesh.indices
            for v in (mesh.vertices[segment[0]], mesh.vertices[segment[1]])
        ]
        centre = hex_to_world(SPEC, ORIGIN)
        inner = [
            point
            for point in ends
            if math.dist(point, (centre.x_km, centre.y_km)) < SIDE * 1.5
        ]
        shared = [point for point in inner if ends.count(point) == 2]
        assert len(shared) > 0

    def test_corner_touch_dropped(self) -> None:
        """A line through only the hex's extreme corner draws nothing there."""
        offsets = [
            point.x_km - point.y_km
            for point in (
                corner_to_world(SPEC, corner)
                for edge in tile_edges(ORIGIN)
                for corner in edge_corners(edge)
            )
        ]
        # Spacing equal to the largest offset: lines k = -1, 0, 1 touch the
        # two extreme corners and pass through the centre.
        mesh = hatch_mesh(SPEC, [ORIGIN], max(offsets))
        assert len(mesh.indices) == 1
        start, end = mesh.vertices[0], mesh.vertices[1]
        midpoint = ((start[0] + end[0]) / 2, (start[2] + end[2]) / 2)
        assert midpoint == pytest.approx((0.0, 0.0))
