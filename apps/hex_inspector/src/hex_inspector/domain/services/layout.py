"""
Conversion between hexes and the world km frame (ADR-006 §1).

World frame: x east, y north, in km; the origin is the centre of hex (0, 0, 0)
at every level. Hexes are flat-top. With w = across-flats size::

    x_km = (sqrt(3) / 2) * w * q
    y_km = -w * (q / 2 + r)

This is the Red Blob Games flat-top layout with y flipped to point north.
The N neighbour lies exactly w due north.

Reference: https://www.redblobgames.com/grids/hexagons/#hex-to-pixel
"""

import math

from hex_inspector.domain.models.direction import CornerDirection
from hex_inspector.domain.models.grid import Extent, GridSpec, WorldPoint
from hex_inspector.domain.models.hex_coord import HexCoord
from hex_inspector.domain.models.places import Corner

_SQRT3 = math.sqrt(3)

# Corner offsets from the hex centre, as (x in circumradii, y in across-flats).
_CORNER_OFFSETS: dict[CornerDirection, tuple[float, float]] = {
    CornerDirection.NE: (0.5, 0.5),
    CornerDirection.E: (1.0, 0.0),
    CornerDirection.SE: (0.5, -0.5),
    CornerDirection.SW: (-0.5, -0.5),
    CornerDirection.W: (-1.0, 0.0),
    CornerDirection.NW: (-0.5, 0.5),
}


def hex_to_world(spec: GridSpec, tile: HexCoord) -> WorldPoint:
    """
    Return the centre of a hex in the world frame.

    Example:
        >>> hex_to_world(GridSpec("L0", 40.0), HexCoord(0, -1, 1))
        WorldPoint(x_km=0.0, y_km=40.0)
    """
    w = spec.across_flats_km
    return WorldPoint(_SQRT3 / 2 * w * tile.q, -w * (tile.q / 2 + tile.r))


def world_to_hex(spec: GridSpec, point: WorldPoint) -> HexCoord:
    """
    Return the hex containing a point.

    A point exactly on a boundary between hexes is resolved deterministically,
    but not by edge or corner ownership: floating point cannot decide "exactly
    on" reliably. The ownership rule for exact boundaries (ADR-006 §3) comes
    with multi-scale grids, using exact integer arithmetic.
    """
    w = spec.across_flats_km
    q = 2 * point.x_km / (_SQRT3 * w)
    r = -point.y_km / w - q / 2
    return _cube_round(q, r, -q - r)


def corner_to_world(spec: GridSpec, corner: Corner) -> WorldPoint:
    """Return the position of a corner in the world frame."""
    centre = hex_to_world(spec, corner.tile)
    dx, dy = _CORNER_OFFSETS[corner.side]
    return WorldPoint(
        centre.x_km + dx * spec.circumradius_km,
        centre.y_km + dy * spec.across_flats_km,
    )


def hexes_in_extent(spec: GridSpec, extent: Extent) -> list[HexCoord]:
    """
    Return every hex whose centre lies inside the extent, ordered by q then r.

    Centres on the extent's edge count as inside.
    """
    w = spec.across_flats_km
    column_km = _SQRT3 / 2 * w
    # Candidate ranges are padded by one and then filtered exactly.
    q_min = math.floor(extent.min_x_km / column_km) - 1
    q_max = math.ceil(extent.max_x_km / column_km) + 1
    result: list[HexCoord] = []
    for q in range(q_min, q_max + 1):
        r_min = math.floor(-extent.max_y_km / w - q / 2) - 1
        r_max = math.ceil(-extent.min_y_km / w - q / 2) + 1
        for r in range(r_min, r_max + 1):
            tile = HexCoord(q, r, -q - r)
            if extent.contains(hex_to_world(spec, tile)):
                result.append(tile)
    return result


def _cube_round(q: float, r: float, s: float) -> HexCoord:
    """Round fractional cube coordinates to the nearest hex."""
    rq, rr, rs = round(q), round(r), round(s)
    dq, dr, ds = abs(rq - q), abs(rr - r), abs(rs - s)
    if dq > dr and dq > ds:
        rq = -rr - rs
    elif dr > ds:
        rr = -rq - rs
    else:
        rs = -rq - rr
    return HexCoord(rq, rr, rs)
