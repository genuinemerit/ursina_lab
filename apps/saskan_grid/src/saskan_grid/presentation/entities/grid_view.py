"""
The hex grid in the scene: one tile mesh and one outline mesh (DD-006 D2).

Geometry comes from ``presentation.scene``; this module only hands it to
Ursina. Recolouring rewrites the tile mesh's vertex colours.
"""

from collections.abc import Sequence

from panda3d.core import TransparencyAttrib
from ursina import Entity, Mesh, color

from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.presentation.scene import (
    VERTICES_PER_TILE,
    outline_mesh,
    tile_mesh,
)
from saskan_grid.presentation.style import Palette, Rgba


class GridView(Entity):  # type: ignore[misc]
    """The tiles of one grid level, coloured per tile."""

    def __init__(
        self, spec: GridSpec, tiles: Sequence[HexCoord], palette: Palette
    ) -> None:
        """Build the tile and outline meshes."""
        super().__init__()
        tiles_data = tile_mesh(spec, tiles)
        self._tile_count = len(tiles)
        self._mesh = Mesh(
            vertices=list(tiles_data.vertices),
            triangles=list(tiles_data.indices),
            colors=[color.white] * len(tiles_data.vertices),
            static=False,
        )
        self.tiles = Entity(
            parent=self, model=self._mesh, shader="unlit_shader", double_sided=True
        )
        # Tile colours carry the tile opacity as alpha (DD-010 D6).
        self.tiles.set_transparency(TransparencyAttrib.M_alpha)
        lines = outline_mesh(spec, tiles)
        self.outline = Entity(
            parent=self,
            model=Mesh(
                vertices=list(lines.vertices),
                triangles=list(lines.indices),
                mode="line",
                thickness=palette.outline_thickness,
            ),
            color=color.rgba(*palette.outline),
            shader="unlit_shader",
        )
        # The map is flat, so the outline is drawn after the tiles with no depth
        # test. A small height or a depth offset is lost in depth precision at
        # map distances (the camera is about 1,000 km up).
        self.outline.always_on_top = True

    def as_context(self, on: bool) -> None:
        """
        Draw the grid as faded context under a patch, or as the map (DD-014 D6).

        As context, tiles and outline go to Panda3D's "background" bin after
        the underlay (slot 0) and write no depth, so the patch's tiles and
        lines always draw over them. A height offset would be lost in depth
        precision at map distances.
        """
        if on:
            self.tiles.set_bin("background", 1)
            self.tiles.set_depth_write(False)
            self.outline.set_bin("background", 2)
        else:
            self.tiles.clear_bin()
            self.tiles.set_depth_write(True)
            self.outline.always_on_top = True

    def recolor(self, colors: Sequence[Rgba]) -> None:
        """Set one colour per tile, in the order the tiles were given."""
        if len(colors) != self._tile_count:
            raise ValueError(f"expected {self._tile_count} colours, got {len(colors)}")
        self._mesh.colors = [
            color.rgba(*rgba) for rgba in colors for _ in range(VERTICES_PER_TILE)
        ]
        self._mesh.generate()
