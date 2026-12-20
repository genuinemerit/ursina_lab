"""
The help panel: every key and mouse command, bottom right (DD-009 D11).

What it says comes from ``presentation.help_content``; this module only draws
it with Ursina. While hidden, a faint hint stays in its corner.
"""

from ursina import Entity, Text, camera, color, window

from saskan_grid.presentation.help_content import HelpContent

MARGIN = 0.02
PADDING = 0.012
LINE_HEIGHT = 0.026
TEXT_SCALE = 0.75
KEYS_WIDTH = 0.26
WIDTH = 0.5
BACKGROUND = color.rgba(0.08, 0.08, 0.08, 0.75)


class HelpPanel(Entity):  # type: ignore[misc]
    """A translucent list of commands anchored to the bottom-right corner."""

    def __init__(self, content: HelpContent, shown: bool) -> None:
        """Draw the panel and hint; show one of them."""
        super().__init__(parent=camera.ui)
        right, bottom = window.bottom_right.x - MARGIN, window.bottom_right.y + MARGIN
        height = PADDING * 2 + LINE_HEIGHT * (len(content.lines) + 1.3)
        self._box = (right - WIDTH, bottom, right, bottom + height)
        self.panel = Entity(parent=self, position=(right - WIDTH, bottom + height))
        Entity(
            parent=self.panel,
            model="quad",
            origin=(-0.5, 0.5),
            scale=(WIDTH, height),
            color=BACKGROUND,
            z=1,
        )
        y = -PADDING
        Text(
            parent=self.panel,
            text=content.title,
            x=PADDING,
            y=y,
            origin=(-0.5, 0.5),
            scale=TEXT_SCALE * 1.1,
        )
        y -= LINE_HEIGHT * 1.3
        for line in content.lines:
            Text(
                parent=self.panel,
                text=line.keys,
                x=PADDING,
                y=y,
                origin=(-0.5, 0.5),
                scale=TEXT_SCALE,
            )
            Text(
                parent=self.panel,
                text=line.action,
                x=PADDING + KEYS_WIDTH,
                y=y,
                origin=(-0.5, 0.5),
                scale=TEXT_SCALE,
                color=color.light_gray,
            )
            y -= LINE_HEIGHT
        self.hint = Text(
            parent=self,
            text=content.hint,
            x=right,
            y=bottom,
            origin=(0.5, -0.5),
            scale=TEXT_SCALE,
            color=color.rgba(1, 1, 1, 0.45),
        )
        self._shown = shown
        self._apply()

    def toggle(self) -> None:
        """Show or hide the panel; the hint shows while it is hidden."""
        self._shown = not self._shown
        self._apply()

    def contains(self, x: float, y: float) -> bool:
        """Whether a UI point (e.g. the mouse) is over the shown panel."""
        left, bottom, right, top = self._box
        return self._shown and left <= x <= right and bottom <= y <= top

    def _apply(self) -> None:
        self.panel.enabled = self._shown
        self.hint.enabled = not self._shown
