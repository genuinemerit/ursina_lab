"""
Image pixels ↔ world km for an aligned image source (ADR-007 §4, DD-010 D4).

Pixel (column, row) counts from the image's top-left corner; world x grows
east, y north. A pixel position is its top-left corner, so pixel centres sit
at whole numbers plus one half.
"""

from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.domain.models.grid import Extent, WorldPoint


def pixel_to_world(alignment: ImageAlignment, column: float, row: float) -> WorldPoint:
    """
    Return the world point at a pixel position.

    Example:
        >>> a = ImageAlignment("map.jpg", 100, 50, 2.0, (50.0, 25.0))
        >>> pixel_to_world(a, 60.0, 20.0)
        WorldPoint(x_km=20.0, y_km=10.0)
    """
    origin_column, origin_row = alignment.origin_px
    return WorldPoint(
        (column - origin_column) * alignment.km_per_px,
        (origin_row - row) * alignment.km_per_px,
    )


def world_to_pixel(alignment: ImageAlignment, point: WorldPoint) -> tuple[float, float]:
    """Return the pixel position (column, row) of a world point."""
    origin_column, origin_row = alignment.origin_px
    return (
        origin_column + point.x_km / alignment.km_per_px,
        origin_row - point.y_km / alignment.km_per_px,
    )


def image_extent(alignment: ImageAlignment) -> Extent:
    """Return the world rectangle the whole image covers."""
    top_left = pixel_to_world(alignment, 0.0, 0.0)
    bottom_right = pixel_to_world(alignment, alignment.width_px, alignment.height_px)
    return Extent(top_left.x_km, bottom_right.y_km, bottom_right.x_km, top_left.y_km)
