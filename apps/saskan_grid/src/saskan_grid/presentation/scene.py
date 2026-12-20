"""
Scene geometry: the world frame in Ursina's coordinates (DD-006 D1, D2).

One scene unit is one km. Ursina is y-up, so world ``(x_km, y_km)`` maps to
scene ``(x, 0, z)`` with ``x = x_km`` and ``z = y_km``. Seen from above,
north is up the screen and east is right. Nothing here imports Ursina.
"""

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from saskan_grid.domain.models.grid import Extent, GridSpec, WorldPoint
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.places import Corner, Edge
from saskan_grid.domain.services.layout import corner_to_world, hex_to_world
from saskan_grid.domain.services.places import edge_corners, tile_corners, tile_edges

Vec3 = tuple[float, float, float]

# Vertices per tile in the tile mesh: the centre, then six corners.
VERTICES_PER_TILE = 7

# Hatch lines shorter than this (a line touching a hex at one corner) are
# dropped.
_MIN_LENGTH_KM = 1e-6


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


def _edge_ends(spec: GridSpec, edge: Edge) -> tuple[WorldPoint, WorldPoint]:
    start, end = edge_corners(edge)
    return corner_to_world(spec, start), corner_to_world(spec, end)


def _lerp(start: WorldPoint, end: WorldPoint, fraction: float) -> WorldPoint:
    return WorldPoint(
        start.x_km + (end.x_km - start.x_km) * fraction,
        start.y_km + (end.y_km - start.y_km) * fraction,
    )


def edge_mesh(
    spec: GridSpec,
    edges: Iterable[Edge],
    dash: tuple[float, float] | None = None,
) -> MeshData:
    """
    Return line segments along edges, solid or dashed.

    Args:
        spec: The grid level.
        edges: The edges to draw.
        dash: (dash_km, gap_km) for a dashed line, restarting at each edge's
            first corner; None for solid.
    """
    vertices: list[Vec3] = []
    segments: list[tuple[int, ...]] = []
    for edge in edges:
        start, end = _edge_ends(spec, edge)
        if dash is None:
            pieces = [(0.0, 1.0)]
        else:
            length = math.dist((start.x_km, start.y_km), (end.x_km, end.y_km))
            pieces = _dashes(length, dash)
        for low, high in pieces:
            segments.append((len(vertices), len(vertices) + 1))
            vertices.append(scene_point(_lerp(start, end, low)))
            vertices.append(scene_point(_lerp(start, end, high)))
    return MeshData(tuple(vertices), tuple(segments))


def _dashes(length: float, dash: tuple[float, float]) -> list[tuple[float, float]]:
    """Return the dashes along a line of the given length, as fractions."""
    dash_km, gap_km = dash
    pieces: list[tuple[float, float]] = []
    position = 0.0
    while position < length:
        pieces.append((position / length, min(position + dash_km, length) / length))
        position += dash_km + gap_km
    return pieces


def hatch_mesh(
    spec: GridSpec, tiles: Iterable[HexCoord], spacing_km: float
) -> MeshData:
    """
    Return 45° hatch lines over the tiles, cut to each hex.

    All lines belong to one family, ``x_km - y_km = k * spacing_km``, so a line
    crossing two neighbouring tiles meets itself at their shared edge.
    """
    vertices: list[Vec3] = []
    segments: list[tuple[int, ...]] = []
    for tile in tiles:
        corners = [corner_to_world(spec, corner) for corner in tile_corners(tile)]
        offsets = [point.x_km - point.y_km for point in corners]
        first = math.ceil(min(offsets) / spacing_km)
        last = math.floor(max(offsets) / spacing_km)
        for step in range(first, last + 1):
            line = _clip(corners, offsets, step * spacing_km)
            if line is not None:
                segments.append((len(vertices), len(vertices) + 1))
                vertices.extend(scene_point(point) for point in line)
    return MeshData(tuple(vertices), tuple(segments))


def _clip(
    corners: Sequence[WorldPoint], offsets: Sequence[float], offset: float
) -> tuple[WorldPoint, WorldPoint] | None:
    """Return where the line x - y = offset crosses a convex polygon."""
    crossings: list[WorldPoint] = []
    for index, start in enumerate(corners):
        following = (index + 1) % len(corners)
        low, high = offsets[index], offsets[following]
        if low != high and min(low, high) <= offset <= max(low, high):
            fraction = (offset - low) / (high - low)
            crossings.append(_lerp(start, corners[following], fraction))
    # The offset lies within the polygon's range, so there are always at least
    # two crossings; a line through one corner gives two equal points.
    crossings.sort(key=lambda point: point.x_km + point.y_km)
    start, end = crossings[0], crossings[-1]
    if math.dist((start.x_km, start.y_km), (end.x_km, end.y_km)) < _MIN_LENGTH_KM:
        return None
    return start, end


def extent_centre(extent: Extent) -> Vec3:
    """Return the scene position of the extent's centre."""
    return scene_point(
        WorldPoint(
            (extent.min_x_km + extent.max_x_km) / 2,
            (extent.min_y_km + extent.max_y_km) / 2,
        )
    )


def union(first: Extent, second: Extent) -> Extent:
    """Return the smallest extent holding both."""
    return Extent(
        min(first.min_x_km, second.min_x_km),
        min(first.min_y_km, second.min_y_km),
        max(first.max_x_km, second.max_x_km),
        max(first.max_y_km, second.max_y_km),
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
