"""Tests for counting an image's pixels inside a hex (DD-018 D3)."""

from PIL import Image

from saskan_grid.domain.models import GridSpec, HexCoord, ImageAlignment
from saskan_grid.infrastructure.importers.pixels import (
    counted,
    hex_corners,
    hex_window,
    kept_pixels,
    value_counts,
)

SPEC = GridSpec("L0", 40.0)
PLAIN = ImageAlignment("map.png", 200, 100, 1.0, (100, 50))
BOXED = ImageAlignment("map.png", 200, 100, 1.0, (100, 50), ((0, 0, 100, 100),))
ORIGIN = HexCoord(0, 0, 0)


def test_corners_scaled() -> None:
    """Corners at half scale are half the pixel positions."""
    full = hex_corners(PLAIN, SPEC, ORIGIN)
    half = hex_corners(PLAIN, SPEC, ORIGIN, 0.5)
    assert half == [(x / 2, y / 2) for x, y in full]
    assert min(x for x, _ in full) < 100 < max(x for x, _ in full)


def test_kept_pixels() -> None:
    """No boxes, no mask; a box is 0 inside, 255 outside, scaled."""
    assert kept_pixels(PLAIN, (200, 100)) is None
    keep = kept_pixels(BOXED, (100, 50), 0.5)
    assert keep is not None
    assert keep.getpixel((49, 10)) == 0
    assert keep.getpixel((50, 10)) == 255


def test_window_and_counts() -> None:
    """Ignored pixels leave the count; a wholly ignored hex has no window."""
    image = Image.new("L", (200, 100), 0)
    image.paste(255, (100, 0, 200, 100))
    corners = hex_corners(PLAIN, SPEC, ORIGIN)
    whole = hex_window(image.size, corners)
    assert whole is not None
    half = hex_window(image.size, corners, kept_pixels(BOXED, image.size))
    assert half is not None
    assert counted(half) < counted(whole)
    assert value_counts(image, half)[255] == counted(half)
    west = hex_corners(PLAIN, SPEC, HexCoord(-2, 1, 1))
    assert hex_window(image.size, west, kept_pixels(BOXED, image.size)) is None


def test_off_image() -> None:
    """A hex wholly off the image has no window."""
    far = hex_corners(PLAIN, SPEC, HexCoord(10, 0, -10))
    assert hex_window((200, 100), far) is None
