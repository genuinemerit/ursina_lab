"""
The reference image under the map (DD-010 D5).

One textured quad over the image's world extent, at map level. It is drawn
first (Panda3D's "background" bin) without writing depth, so tiles, lines
and marks all draw over it. The file is read with Pillow, so any format
Pillow reads works, WebP included, which Panda3D cannot read (DD-018 D2).
"""

from pathlib import Path

from PIL import Image
from ursina import Entity, Mesh, Texture

from saskan_grid.domain.models.grid import Extent


class UnderlayView(Entity):  # type: ignore[misc]
    """An image lying flat on the map, north up."""

    def __init__(self, image: Path, extent: Extent) -> None:
        """Load the image and stretch it over the extent."""
        west, south = extent.min_x_km, extent.min_y_km
        east, north = extent.max_x_km, extent.max_y_km
        super().__init__(
            model=Mesh(
                vertices=[
                    (west, 0, south),
                    (east, 0, south),
                    (east, 0, north),
                    (west, 0, north),
                ],
                triangles=[(0, 1, 2), (0, 2, 3)],
                uvs=[(0, 0), (1, 0), (1, 1), (0, 1)],
            ),
            texture=_texture(image),
            shader="unlit_shader",
            double_sided=True,
        )
        self.set_bin("background", 0)
        self.set_depth_write(False)


def _texture(image: Path) -> Texture:
    with Image.open(image) as opened:
        return Texture(opened.convert("RGB"))
