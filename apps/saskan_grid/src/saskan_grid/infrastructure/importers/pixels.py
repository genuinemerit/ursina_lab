"""
Pixels of an aligned image that fall inside a hex (DD-012 D3, DD-018 D3).

Importers count the pixels of a mask or label image inside each tile's hex.
Ignore boxes (``ImageAlignment.ignore_px``, e.g. a scale bar) are left out of
every count. Images may be worked on at a scale: 0.5 means half the size of
the source image in each direction.
"""

import math

from PIL import Image, ImageDraw

from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.services.alignment import world_to_pixel
from saskan_grid.domain.services.layout import corner_to_world
from saskan_grid.domain.services.places import tile_corners

# A window onto an image: its box (left, top, right, bottom) and a mask of the
# same size, 255 on pixels that count.
Window = tuple[tuple[int, int, int, int], Image.Image]

KEEP = 255
SKIP = 0


def hex_corners(
    alignment: ImageAlignment, spec: GridSpec, tile: HexCoord, scale: float = 1.0
) -> list[tuple[float, float]]:
    """Return the tile's corners in pixels of the image at the scale."""
    corners = []
    for corner in tile_corners(tile):
        x, y = world_to_pixel(alignment, corner_to_world(spec, corner))
        corners.append((x * scale, y * scale))
    return corners


def kept_pixels(
    alignment: ImageAlignment, size: tuple[int, int], scale: float = 1.0
) -> Image.Image | None:
    """
    Return a mask of the given size, 255 where pixels count and 0 inside the
    ignore boxes, or None if the image has no ignore boxes.
    """
    if not alignment.ignore_px:
        return None
    keep = Image.new("L", size, KEEP)
    draw = ImageDraw.Draw(keep)
    for left, top, right, bottom in alignment.ignore_px:
        draw.rectangle(
            (
                math.floor(left * scale),
                math.floor(top * scale),
                math.ceil(right * scale) - 1,
                math.ceil(bottom * scale) - 1,
            ),
            fill=SKIP,
        )
    return keep


def hex_window(
    size: tuple[int, int],
    corners: list[tuple[float, float]],
    keep: Image.Image | None = None,
) -> Window | None:
    """
    Return the window of a polygon's on-image part, with ignored pixels left
    out, or None if no pixel of it counts.
    """
    width, height = size
    left = max(0, math.floor(min(x for x, _ in corners)))
    top = max(0, math.floor(min(y for _, y in corners)))
    right = min(width, math.ceil(max(x for x, _ in corners)))
    bottom = min(height, math.ceil(max(y for _, y in corners)))
    if right <= left or bottom <= top:
        return None
    box = (left, top, right, bottom)
    shape = Image.new("L", (right - left, bottom - top), SKIP)
    ImageDraw.Draw(shape).polygon([(x - left, y - top) for x, y in corners], fill=KEEP)
    if keep is not None:
        shape.paste(SKIP, mask=keep.crop(box).point(lambda level: 255 - level))
    if shape.getbbox() is None:
        return None
    return box, shape


def counted(window: Window) -> int:
    """Return how many pixels of the window count."""
    return window[1].histogram()[KEEP]


def value_counts(image: Image.Image, window: Window) -> list[int]:
    """Return the histogram of an "L" image over the window's counted pixels."""
    box, shape = window
    return image.crop(box).histogram(shape)
