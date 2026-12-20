"""
The heads-up display: layer, day and legend, top left (DD-006 D8).

What it says comes from ``presentation.hud_content``; this module only draws
it with Ursina.
"""

from ursina import Entity, Text, camera, color, window

from saskan_grid.presentation.hud_content import HudContent

LINE_HEIGHT = 0.03
SWATCH_SIZE = 0.022
MARGIN = 0.02


class Hud(Entity):  # type: ignore[misc]
    """A text panel in the top-left corner of the window."""

    def __init__(self) -> None:
        """Create the title and subtitle; the legend is filled by show()."""
        super().__init__(parent=camera.ui)
        left, top = window.top_left.x + MARGIN, window.top_left.y - MARGIN
        self.position = (left, top)
        self.title = Text(parent=self, text="", scale=1.4, origin=(-0.5, 0.5))
        self.subtitle = Text(
            parent=self, text="", y=-0.045, origin=(-0.5, 0.5), color=color.light_gray
        )
        self._legend: list[Entity] = []

    def show(self, content: HudContent) -> None:
        """Replace the panel's text and legend."""
        self.title.text = content.title
        self.subtitle.text = content.subtitle
        for entity in self._legend:
            entity.parent = None
            entity.disable()
        self._legend.clear()
        y = -0.09
        for line in content.legend:
            if line.color is not None:
                self._legend.append(
                    Entity(
                        parent=self,
                        model="quad",
                        color=color.rgba(*line.color),
                        scale=SWATCH_SIZE,
                        position=(SWATCH_SIZE / 2, y - SWATCH_SIZE / 2),
                    )
                )
            self._legend.append(
                Text(
                    parent=self,
                    text=line.text,
                    x=SWATCH_SIZE * 1.6,
                    y=y,
                    origin=(-0.5, 0.5),
                )
            )
            y -= LINE_HEIGHT
