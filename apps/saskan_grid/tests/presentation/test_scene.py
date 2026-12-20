"""Tests for scene geometry: orientation, meshes and camera fit."""

import math

import pytest

from saskan_grid.domain.models import Extent, GridSpec, HexCoord, WorldPoint
from saskan_grid.domain.services import hexes_in_extent, in_range
from saskan_grid.presentation.scene import (
    VERTICES_PER_TILE,
    camera_height,
    extent_centre,
    outline_mesh,
    padded,
    union,
    scene_point,
    tile_mesh,
)

SPEC = GridSpec("L0", 40.0)
TESTBED = Extent(-210.0, -240.0, 175.0, 220.0)


class TestScenePoint:
    """World km to scene units."""

    def test_axes(self) -> None:
        """x east stays x; y north becomes z; height is y."""
        assert scene_point(WorldPoint(3.0, 4.0)) == (3.0, 0.0, 4.0)
        assert scene_point(WorldPoint(3.0, 4.0), 2.0) == (3.0, 2.0, 4.0)

    def test_north_is_plus_z(self) -> None:
        """The N neighbour of the origin lies at +z; NE lies at +x."""
        mesh = tile_mesh(SPEC, [HexCoord(0, 0, 0), HexCoord(0, -1, 1)])
        north_centre = mesh.vertices[VERTICES_PER_TILE]
        assert north_centre[0] == pytest.approx(0.0)
        assert north_centre[2] == pytest.approx(40.0)
        east = tile_mesh(SPEC, [HexCoord(1, -1, 0)]).vertices[0]
        assert east[0] > 0 and east[2] > 0


class TestTileMesh:
    """One fan of six triangles per tile."""

    def test_counts(self) -> None:
        """144 tiles give 1,008 vertices and 864 triangles."""
        tiles = hexes_in_extent(SPEC, TESTBED)
        mesh = tile_mesh(SPEC, tiles)
        assert len(tiles) == 144
        assert len(mesh.vertices) == 144 * VERTICES_PER_TILE == 1008
        assert len(mesh.indices) == 864

    def test_fan(self) -> None:
        """Each triangle joins the centre and two neighbouring corners."""
        mesh = tile_mesh(SPEC, [HexCoord(0, 0, 0)])
        assert mesh.indices == (
            (0, 1, 2),
            (0, 2, 3),
            (0, 3, 4),
            (0, 4, 5),
            (0, 5, 6),
            (0, 6, 1),
        )
        centre = mesh.vertices[0]
        for corner in mesh.vertices[1:]:
            distance = math.dist(centre, corner)
            assert distance == pytest.approx(SPEC.circumradius_km)

    def test_flat(self) -> None:
        """Everything lies in the ground plane."""
        mesh = tile_mesh(SPEC, [HexCoord(2, -1, -1)])
        assert {vertex[1] for vertex in mesh.vertices} == {0.0}


class TestOutlineMesh:
    """Each edge drawn once."""

    def test_single_hex(self) -> None:
        """One hex: six corners, six segments."""
        mesh = outline_mesh(SPEC, [HexCoord(0, 0, 0)])
        assert len(mesh.vertices) == 6
        assert len(mesh.indices) == 6

    def test_shared_edges_once(self) -> None:
        """Seven hexes (a hex and its ring) share 12 inner edges: 30 in all."""
        mesh = outline_mesh(SPEC, list(in_range(HexCoord(0, 0, 0), 1)), height=1.0)
        assert len(mesh.indices) == 7 * 6 - 12
        assert len(mesh.vertices) == 24
        assert len(set(mesh.indices)) == len(mesh.indices)
        assert {vertex[1] for vertex in mesh.vertices} == {1.0}

    def test_segments_are_edges(self) -> None:
        """Every segment is one hex side long."""
        mesh = outline_mesh(SPEC, hexes_in_extent(SPEC, TESTBED))
        for start, end in mesh.indices:
            length = math.dist(mesh.vertices[start], mesh.vertices[end])
            assert length == pytest.approx(SPEC.circumradius_km)


class TestCamera:
    """Fitting the extent in view."""

    def test_centre(self) -> None:
        """The centre of the extent, in scene units."""
        assert extent_centre(Extent(-10.0, -20.0, 30.0, 40.0)) == (10.0, 0.0, 10.0)

    def test_padded(self) -> None:
        """Padding grows every side."""
        assert padded(Extent(0.0, 0.0, 1.0, 1.0), 2.0) == Extent(-2.0, -2.0, 3.0, 3.0)

    def test_union(self) -> None:
        """The union holds both extents."""
        assert union(Extent(0, 0, 1, 1), Extent(-2, 0.5, 0.5, 3)) == Extent(-2, 0, 1, 3)

    def test_wide_extent(self) -> None:
        """A wide extent is fitted by width: half width / tan(fov / 2)."""
        height = camera_height(Extent(-100.0, -10.0, 100.0, 10.0), 90.0, 1.0, 1.0)
        assert height == pytest.approx(100.0)

    def test_tall_extent(self) -> None:
        """A tall extent is fitted by height, scaled by the aspect ratio."""
        height = camera_height(Extent(-10.0, -100.0, 10.0, 100.0), 90.0, 2.0, 1.5)
        assert height == pytest.approx(100.0 * 2.0 * 1.5)
