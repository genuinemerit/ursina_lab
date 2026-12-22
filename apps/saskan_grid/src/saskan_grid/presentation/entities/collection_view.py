"""
Collected tiles, marked on the map (DD-015 D11).

A light fill (Panda3D's "fixed" bin, slot 1, under the borders) and an
outline (slot 48, above the borders, below the parent outline at 49). The
marks are rebuilt whenever the collection changes.
"""

from collections.abc import Collection

from ursina import Entity, Mesh, color

from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.presentation.scene import outline_mesh, tile_mesh
from saskan_grid.presentation.style import CollectSettings

FILL_SLOT = 1
OUTLINE_SLOT = 48


class CollectionView(Entity):  # type: ignore[misc]
    """The collected tiles of one grid level."""

    def __init__(self, spec: GridSpec, settings: CollectSettings) -> None:
        """Start with nothing marked."""
        super().__init__()
        self.spec = spec
        self.settings = settings
        self._marks: list[Entity] = []
        self._shown: frozenset[HexCoord] = frozenset()

    def show(self, tiles: Collection[HexCoord]) -> None:
        """Mark exactly these tiles."""
        wanted = frozenset(tiles)
        if wanted == self._shown:
            return
        self._shown = wanted
        for entity in self._marks:
            entity.parent = None
            entity.disable()
        self._marks.clear()
        if not wanted:
            return
        ordered = sorted(wanted, key=lambda tile: (tile.q, tile.r))
        fill = tile_mesh(self.spec, ordered)
        lines = outline_mesh(self.spec, ordered)
        outline = self.settings.outline
        for data, mode, thickness, rgba, slot in (
            (fill, "triangle", 1.0, self.settings.fill, FILL_SLOT),
            (lines, "line", outline.thickness, outline.color, OUTLINE_SLOT),
        ):
            entity = Entity(
                parent=self,
                model=Mesh(
                    vertices=list(data.vertices),
                    triangles=list(data.indices),
                    mode=mode,
                    thickness=thickness,
                ),
                color=color.rgba(*rgba),
                shader="unlit_shader",
                double_sided=True,
            )
            entity.always_on_top = True
            entity.set_bin("fixed", slot)
            self._marks.append(entity)
