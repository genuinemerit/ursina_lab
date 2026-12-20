"""
Scene geometry: the world frame in Ursina's coordinates (DD-006 D1, D2).

One scene unit is one km. Ursina is y-up, so world ``(x_km, y_km)`` maps to
scene ``(x, 0, z)`` with ``x = x_km`` and ``z = y_km``. Seen from above,
north is up the screen and east is right. Nothing here imports Ursina.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from saskan_grid.domain.models.grid import Extent, GridSpec, WorldPoint
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.places import Corner, Edge
from saskan_grid.domain.services.layout import corner_to_world, hex_to_world
from saskan_grid.domain.services.places import edge_corners, tile_corners, tile_edges

Vec3 = tuple[float, float, float]

# Vertices per tile in the tile mesh: the centre, then six corners.
VERTICES_PER_TILE = 7


def scene_point(point: WorldPoint, height: float = 0.0) -> Vec3:
    """Return the scene position of a world point at a height in km."""
    return (point.x_km, height, point.y_km)


@dataclass(frozen=True, slots=True)
class MeshData:
    """
    Vertices and index groups for an Ursina mesh.

    Attributes:
        vertices: Scene positions.
        indices: Triangles (three indices) or line segments (two).
    """

    vertices: tuple[Vec3, ...]
    indices: tuple[tuple[int, ...], ...]


def tile_mesh(spec: GridSpec, tiles: Sequence[HexCoord]) -> MeshData:
    """
    Return one mesh for all tiles: each a fan of six triangles.

    Tile i uses vertices ``7 i`` (centre) to ``7 i + 6`` (corners NE, E, SE,
    SW, W, NW), so per-tile colours repeat each colour seven times.
    """
    vertices: list[Vec3] = []
    triangles: list[tuple[int, ...]] = []
    for index, tile in enumerate(tiles):
        base = index * VERTICES_PER_TILE
        vertices.append(scene_point(hex_to_world(spec, tile)))
        vertices.extend(
            scene_point(corner_to_world(spec, corner)) for corner in tile_corners(tile)
        )
        for side in range(6):
            triangles.append((base, base + 1 + side, base + 1 + (side + 1) % 6))
    return MeshData(tuple(vertices), tuple(triangles))


def outline_mesh(
    spec: GridSpec, tiles: Sequence[HexCoord], height: float = 0.0
) -> MeshData:
    """Return line segments for every edge of the tiles, each drawn once."""
    corner_index: dict[Corner, int] = {}
    vertices: list[Vec3] = []
    segments: list[tuple[int, ...]] = []
    seen: set[Edge] = set()

    def index_of(corner: Corner) -> int:
        if corner not in corner_index:
            corner_index[corner] = len(vertices)
            vertices.append(scene_point(corner_to_world(spec, corner), height))
        return corner_index[corner]

    for tile in tiles:
        for edge in tile_edges(tile):
            if edge not in seen:
                seen.add(edge)
                start, end = edge_corners(edge)
                segments.append((index_of(start), index_of(end)))
    return MeshData(tuple(vertices), tuple(segments))


def extent_centre(extent: Extent) -> Vec3:
    """Return the scene position of the extent's centre."""
    return scene_point(
        WorldPoint(
            (extent.min_x_km + extent.max_x_km) / 2,
            (extent.min_y_km + extent.max_y_km) / 2,
        )
    )


def padded(extent: Extent, padding_km: float) -> Extent:
    """Return the extent grown by padding_km on every side."""
    return Extent(
        extent.min_x_km - padding_km,
        extent.min_y_km - padding_km,
        extent.max_x_km + padding_km,
        extent.max_y_km + padding_km,
    )


def camera_height(
    extent: Extent, horizontal_fov: float, aspect: float, margin: float
) -> float:
    """
    Return the height at which a camera looking straight down sees the extent.

    Args:
        extent: The area to fit.
        horizontal_fov: The camera's horizontal field of view, in degrees.
        aspect: Window width / height.
        margin: Multiplier for space around the extent (1 = none).
    """
    half_tan = math.tan(math.radians(horizontal_fov) / 2)
    half_width = (extent.max_x_km - extent.min_x_km) / 2
    half_height = (extent.max_y_km - extent.min_y_km) / 2
    return max(half_width, half_height * aspect) / half_tan * margin
