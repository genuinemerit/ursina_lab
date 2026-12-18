"""Domain services - hex math, places and layout."""

from hex_inspector.domain.models.direction import CornerDirection, Direction
from hex_inspector.domain.services.hex_math import (
    DIRECTION_VECTORS,
    add,
    all_neighbors,
    distance,
    in_range,
    neighbor,
    opposite,
    scale,
    subtract,
)
from hex_inspector.domain.services.layout import (
    corner_to_world,
    hex_to_world,
    hexes_in_extent,
    world_to_hex,
)
from hex_inspector.domain.services.places import (
    corner_edges,
    corner_of,
    corner_tiles,
    edge_corners,
    edge_of,
    edge_tiles,
    tile_corners,
    tile_edges,
)

__all__ = [
    "CornerDirection",
    "Direction",
    "DIRECTION_VECTORS",
    "add",
    "all_neighbors",
    "corner_edges",
    "corner_of",
    "corner_tiles",
    "corner_to_world",
    "distance",
    "edge_corners",
    "edge_of",
    "edge_tiles",
    "hex_to_world",
    "hexes_in_extent",
    "in_range",
    "neighbor",
    "opposite",
    "scale",
    "subtract",
    "tile_corners",
    "tile_edges",
    "world_to_hex",
]
