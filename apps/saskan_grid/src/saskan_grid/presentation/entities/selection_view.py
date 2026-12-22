"""
The hovered and selected tiles, marked on the map (DD-008 D3, D4).

Geometry comes from ``presentation.scene`` (the same outline and tile meshes
as the grid); this module only hands it to Ursina. Draw order, in Panda3D's
"fixed" bin with no depth test: tile outline (0), selection fill, the border
overlay (``border_view.FIRST_SLOT`` on), hover outline, selection outline.
"""

from ursina import Entity, Mesh, color

from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.presentation.entities.discard import discard
from saskan_grid.presentation.scene import MeshData, outline_mesh, tile_mesh
from saskan_grid.presentation.style import LineStyle, Rgba, SelectionStyle

FILL_SLOT = 1
# Well past the border overlay's groups (a handful).
HOVER_SLOT = 50
OUTLINE_SLOT = 51


class SelectionView(Entity):  # type: ignore[misc]
    """A hover outline and a selected-tile outline with a light fill."""

    def __init__(self, spec: GridSpec, style: SelectionStyle) -> None:
        """Start with nothing hovered or selected."""
        super().__init__()
        self.spec = spec
        self.style = style
        self.hovered: HexCoord | None = None
        self.selected: HexCoord | None = None
        self._hover: list[Entity] = []
        self._selection: list[Entity] = []

    def hover(self, tile: HexCoord | None) -> None:
        """Outline the tile under the mouse, or nothing."""
        if tile == self.hovered:
            return
        self.hovered = tile
        _clear(self._hover)
        if tile is not None:
            self._hover.append(self._lines(tile, self.style.hover, HOVER_SLOT))

    def select(self, tile: HexCoord | None) -> None:
        """Mark the selected tile, or clear the mark."""
        if tile == self.selected:
            return
        self.selected = tile
        _clear(self._selection)
        if tile is not None:
            self._selection.append(self._fill(tile, self.style.fill))
            self._selection.append(self._lines(tile, self.style.outline, OUTLINE_SLOT))

    def _lines(self, tile: HexCoord, line: LineStyle, slot: int) -> Entity:
        data = outline_mesh(self.spec, [tile])
        return self._entity(
            Mesh(
                vertices=list(data.vertices),
                triangles=list(data.indices),
                mode="line",
                thickness=line.thickness,
            ),
            line.color,
            slot,
        )

    def _fill(self, tile: HexCoord, rgba: Rgba) -> Entity:
        data: MeshData = tile_mesh(self.spec, [tile])
        entity = self._entity(
            Mesh(vertices=list(data.vertices), triangles=list(data.indices)),
            rgba,
            FILL_SLOT,
        )
        entity.double_sided = True
        return entity

    def _entity(self, mesh: Mesh, rgba: Rgba, slot: int) -> Entity:
        entity = Entity(
            parent=self, model=mesh, color=color.rgba(*rgba), shader="unlit_shader"
        )
        entity.always_on_top = True
        entity.set_bin("fixed", slot)
        return entity


def _clear(entities: list[Entity]) -> None:
    discard(entities)
    entities.clear()
