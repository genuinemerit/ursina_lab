"""
The border overlay: border lines and claim hatching (DD-007).

What to draw comes from ``FrameBuilder.overlay``; this module only hands the
line groups to Ursina, one mesh per group, above the tile outlines.
"""

from collections.abc import Sequence

from ursina import Entity, Mesh, color

from saskan_grid.presentation.frame import LineGroup

# Draw-order slot of the first group in Panda3D's "fixed" bin. The tile
# outline uses slot 0 (Ursina's always_on_top) and the selection fill slot 1
# (see selection_view); groups follow in order.
FIRST_SLOT = 2


class BorderView(Entity):  # type: ignore[misc]
    """Border lines and hatching, redrawn when the day changes."""

    def __init__(self) -> None:
        """Start empty; show() fills it."""
        super().__init__()
        self._groups: list[Entity] = []
        self._shown = True

    def show(self, groups: Sequence[LineGroup]) -> None:
        """Replace the overlay with the given line groups, in draw order."""
        for entity in self._groups:
            entity.parent = None
            entity.disable()
        self._groups.clear()
        for slot, group in enumerate(groups, start=FIRST_SLOT):
            entity = Entity(
                parent=self,
                model=Mesh(
                    vertices=list(group.mesh.vertices),
                    triangles=list(group.mesh.indices),
                    mode="line",
                    thickness=group.thickness,
                ),
                color=color.rgba(*group.color),
                shader="unlit_shader",
            )
            # Flat map: no depth test (see GridView), ordered by slot.
            entity.always_on_top = True
            entity.set_bin("fixed", slot)
            self._groups.append(entity)

    def toggle(self) -> None:
        """Show or hide the whole overlay."""
        self._shown = not self._shown
        self.enabled = self._shown
