"""
Catalogs of named entities (ADR-005 §1). So far only sources (ADR-007 §3).
"""

import datetime
import math
from dataclasses import dataclass

from saskan_grid.domain.models.tag import tag

# A pixel box: left, top, right, bottom; right and bottom are excluded.
PixelBox = tuple[int, int, int, int]


@dataclass(frozen=True, slots=True)
class ImageAlignment:
    """
    How an image source sits in the world frame (ADR-007 §4, DD-010 D2).

    Aligned by scale and origin only: x grows east with the pixel column,
    y grows north as the pixel row falls.

    Attributes:
        file: The image, relative to the map data root.
        width_px: Image width in pixels.
        height_px: Image height in pixels.
        km_per_px: Scale.
        origin_px: The pixel (column, row) at the world origin.
        ignore_px: Boxes that importers skip, such as a scale bar (DD-018 D3).

    Raises:
        ValueError: If the file is empty, a size or the scale is not positive,
            the origin is not a finite pixel position, or an ignore box is
            empty or not inside the image.
    """

    file: str
    width_px: int
    height_px: int
    km_per_px: float
    origin_px: tuple[float, float]
    ignore_px: tuple[PixelBox, ...] = ()

    def __post_init__(self) -> None:
        """Validate the sizes and scale."""
        if not self.file:
            raise ValueError("image file is empty")
        if self.width_px <= 0 or self.height_px <= 0:
            raise ValueError(
                f"image size must be positive, got {self.width_px} x {self.height_px}"
            )
        if not (math.isfinite(self.km_per_px) and self.km_per_px > 0):
            raise ValueError(f"km_per_px must be positive, got {self.km_per_px}")
        if not all(math.isfinite(value) for value in self.origin_px):
            raise ValueError(f"origin_px must be finite, got {self.origin_px}")
        for left, top, right, bottom in self.ignore_px:
            if not (
                0 <= left < right <= self.width_px
                and 0 <= top < bottom <= self.height_px
            ):
                raise ValueError(
                    f"ignore box {[left, top, right, bottom]} must be non-empty "
                    f"and inside the {self.width_px} x {self.height_px} image"
                )


@dataclass(frozen=True, slots=True)
class Source:
    """
    Where map data came from: a survey, an import, or hand entry.

    Attributes:
        id: Catalog id, a tag such as ``source.inkarnate_map_v1``.
        name: Name tag.
        date: Real-world date of the source.
        notes: Free-text author notes; never displayed.
        image: Alignment of the source's image, for image sources.

    Raises:
        ValueError: If id or name is not a tag.
    """

    id: str
    name: str
    date: datetime.date
    notes: str = ""
    image: ImageAlignment | None = None

    def __post_init__(self) -> None:
        """Validate the tags."""
        tag(self.id)
        tag(self.name)
