"""Tests for image alignment models and pixel ↔ world math (DD-010 D2, D4)."""

import datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from saskan_grid.domain.models import (
    Dataset,
    Extent,
    GridSpec,
    ImageAlignment,
    Source,
    WorldPoint,
)
from saskan_grid.domain.services import image_extent, pixel_to_world, world_to_pixel

MAP = ImageAlignment("references/Saskan_map.jpg", 3072, 2304, 0.641, (1536, 1152))
DAY = datetime.date(2026, 12, 17)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"file": ""}, "file is empty"),
        ({"width_px": 0}, "size must be positive"),
        ({"km_per_px": 0.0}, "km_per_px must be positive"),
        ({"km_per_px": float("nan")}, "km_per_px must be positive"),
        ({"origin_px": (float("inf"), 0.0)}, "origin_px must be finite"),
        ({"ignore_px": ((2, 2, 2, 5),)}, r"ignore box \[2, 2, 2, 5\] must be"),
        ({"ignore_px": ((0, 0, 11, 5),)}, "inside the 10 x 10 image"),
        ({"ignore_px": ((-1, 0, 5, 5),)}, "non-empty"),
    ],
)
def test_alignment_invalid(kwargs: dict[str, object], message: str) -> None:
    """Each bad field is rejected with its name."""
    fields: dict[str, object] = {
        "file": "a.jpg",
        "width_px": 10,
        "height_px": 10,
        "km_per_px": 1.0,
        "origin_px": (5.0, 5.0),
    } | kwargs
    with pytest.raises(ValueError, match=message):
        ImageAlignment(**fields)  # type: ignore[arg-type]


def test_ignore_boxes() -> None:
    """Boxes inside the image, edges included, are kept (DD-018 D3)."""
    image = ImageAlignment("a.jpg", 10, 10, 1.0, (5, 5), ((0, 0, 10, 10), (2, 3, 4, 5)))
    assert image.ignore_px[1] == (2, 3, 4, 5)


class TestPixels:
    """Pixel ↔ world for the Saskan map."""

    def test_origin_and_corners(self) -> None:
        """The origin pixel is the world origin; north is the top row."""
        assert pixel_to_world(MAP, 1536, 1152) == WorldPoint(0.0, 0.0)
        assert pixel_to_world(MAP, 0, 0) == pytest.approx(WorldPoint(-984.576, 738.432))
        extent = image_extent(MAP)
        assert extent.min_x_km == pytest.approx(-984.576)
        assert extent.max_y_km == pytest.approx(738.432)
        assert extent.max_x_km - extent.min_x_km == pytest.approx(3072 * 0.641)

    @given(x=st.floats(-1000, 1000), y=st.floats(-800, 800))
    def test_round_trip(self, x: float, y: float) -> None:
        """world_to_pixel reverses pixel_to_world."""
        column, row = world_to_pixel(MAP, WorldPoint(x, y))
        back = pixel_to_world(MAP, column, row)
        assert back.x_km == pytest.approx(x, abs=1e-9)
        assert back.y_km == pytest.approx(y, abs=1e-9)


def test_underlay_checks() -> None:
    """An underlay must be a source with an image."""
    sources = {
        "source.map": Source("source.map", "source.map.name", DAY, image=MAP),
        "source.plain": Source("source.plain", "source.plain.name", DAY),
    }
    spec, extent = GridSpec("L0", 40.0), Extent(0, 0, 1, 1)
    dataset = Dataset(spec, extent, sources, {}, underlay="source.map")
    assert dataset.underlay_image is MAP
    with pytest.raises(ValueError, match="is not a source"):
        Dataset(spec, extent, sources, {}, underlay="source.none")
    with pytest.raises(ValueError, match="has no image"):
        Dataset(spec, extent, sources, {}, underlay="source.plain")
