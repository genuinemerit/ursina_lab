"""Tests for image sources and dataset underlays (DD-010 D2, D3)."""

from pathlib import Path

import pytest

from saskan_grid.domain.models import ImageAlignment
from tests.data.test_map_repository import DATASET, SOURCES, load

IMAGE_SOURCE = """
[[sources]]
id = "source.map"
name = "source.map.name"
date = "2026-12-17"

[sources.image]
file = "refs/map.jpg"
width_px = 100
height_px = 50
km_per_px = 2.0
origin_px = [50, 25]
"""

WITH_UNDERLAY = DATASET.replace(
    'notes = "fixture"', 'notes = "fixture"\nunderlay = "source.map"'
)


def with_image(tmp_path: Path) -> None:
    """Create the (empty) image file the source names."""
    (tmp_path / "refs").mkdir()
    (tmp_path / "refs" / "map.jpg").write_bytes(b"")


class TestUnderlayData:
    """Loading image sources and underlays."""

    def test_loads(self, tmp_path: Path) -> None:
        """The alignment is read and the underlay resolves to it."""
        with_image(tmp_path)
        dataset = load(tmp_path, sources=SOURCES + IMAGE_SOURCE, dataset=WITH_UNDERLAY)
        assert dataset.underlay == "source.map"
        assert dataset.underlay_image == ImageAlignment(
            "refs/map.jpg", 100, 50, 2.0, (50, 25)
        )
        assert dataset.sources["source.test"].image is None

    def test_ignore_boxes(self, tmp_path: Path) -> None:
        """Ignore boxes are read as tuples (DD-018 D3)."""
        with_image(tmp_path)
        sources = SOURCES + IMAGE_SOURCE + "ignore_px = [[1, 2, 30, 40]]\n"
        dataset = load(tmp_path, sources=sources, dataset=WITH_UNDERLAY)
        assert dataset.underlay_image is not None
        assert dataset.underlay_image.ignore_px == ((1, 2, 30, 40),)

    def test_bad_ignore_box(self, tmp_path: Path) -> None:
        """A box needs four whole numbers (schema)."""
        with_image(tmp_path)
        with pytest.raises(ValueError, match=r"ignore_px\[0\]"):
            load(tmp_path, sources=SOURCES + IMAGE_SOURCE + "ignore_px = [[1, 2]]\n")

    def test_ignore_box_outside(self, tmp_path: Path) -> None:
        """A box must lie inside the image (model)."""
        with_image(tmp_path)
        with pytest.raises(ValueError, match="inside the 100 x 50 image"):
            load(
                tmp_path,
                sources=SOURCES + IMAGE_SOURCE + "ignore_px = [[0, 0, 101, 5]]\n",
            )

    def test_no_underlay(self, tmp_path: Path) -> None:
        """Without an underlay key there is no underlay image."""
        assert load(tmp_path).underlay_image is None

    def test_missing_file(self, tmp_path: Path) -> None:
        """The image file must exist under the map data root."""
        with pytest.raises(
            ValueError, match=r"source 3: image file 'refs/map.jpg' not found"
        ):
            load(tmp_path, sources=SOURCES + IMAGE_SOURCE)

    def test_bad_size(self, tmp_path: Path) -> None:
        """Sizes must be positive whole numbers (schema)."""
        with_image(tmp_path)
        sources = SOURCES + IMAGE_SOURCE.replace("width_px = 100", "width_px = 0")
        with pytest.raises(ValueError, match="sources.toml"):
            load(tmp_path, sources=sources)

    @pytest.mark.parametrize(
        ("underlay", "message"),
        [("source.nothing", "is not a source"), ("source.test", "has no image")],
    )
    def test_bad_underlay(self, tmp_path: Path, underlay: str, message: str) -> None:
        """The underlay must be a source with an image; the error names dataset.toml."""
        with_image(tmp_path)
        dataset = WITH_UNDERLAY.replace("source.map", underlay)
        with pytest.raises(ValueError, match=rf"dataset\.toml: underlay .* {message}"):
            load(tmp_path, sources=SOURCES + IMAGE_SOURCE, dataset=dataset)
