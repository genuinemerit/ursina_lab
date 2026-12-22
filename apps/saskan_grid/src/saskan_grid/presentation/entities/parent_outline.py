"""
The outline of the tile a patch was entered from (DD-014 D6).

Drawn like the selection marks, with no depth test in Panda3D's "fixed" bin,
above the border overlay and below the hover outline.
"""

from ursina import Entity, Mesh, color

from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.presentation.entities.discard import discard
from saskan_grid.presentation.scene import outline_mesh
from saskan_grid.presentation.style import LineStyle

SLOT = 49


class ParentOutline(Entity):  # type: ignore[misc]
    """One hex outline at the parent level, shown while in its patch."""

    def __init__(self, spec: GridSpec, style: LineStyle) -> None:
        """Start hidden."""
        super().__init__()
        self.spec = spec
        self.style = style
        self._line: Entity | None = None

    def show(self, tile: HexCoord) -> None:
        """Outline the tile, replacing any earlier outline."""
        self.hide()
        data = outline_mesh(self.spec, [tile])
        self._line = Entity(
            parent=self,
            model=Mesh(
                vertices=list(data.vertices),
                triangles=list(data.indices),
                mode="line",
                thickness=self.style.thickness,
            ),
            color=color.rgba(*self.style.color),
            shader="unlit_shader",
        )
        self._line.always_on_top = True
        self._line.set_bin("fixed", SLOT)

    def hide(self) -> None:
        """Remove the outline."""
        if self._line is not None:
            discard([self._line])
            self._line = None
