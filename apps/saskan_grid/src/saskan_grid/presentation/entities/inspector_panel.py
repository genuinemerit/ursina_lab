"""
The inspector panel: what the selected tile holds, top right (DD-008 D5).

What it says comes from ``presentation.inspector_content``; this module only
draws it with Ursina. Sizes are Ursina UI units (the window is 1 high).
"""

from ursina import Entity, Text, camera, color, window

from saskan_grid.presentation.inspector_content import InspectorContent, InspectorRow
from saskan_grid.presentation.style import InspectorSettings

MARGIN = 0.02
PADDING = 0.015
LINE_HEIGHT = 0.03  # at text scale 1
FPS_ROOM = 0.035  # space left above the panel for the frame-rate counter
LABEL_SHARE = 0.32  # part of the inner width given to the label column
BACKGROUND = color.rgba(0.08, 0.08, 0.08, 0.82)


class InspectorPanel(Entity):  # type: ignore[misc]
    """A translucent text panel anchored to the window's top-right corner."""

    def __init__(self, settings: InspectorSettings, leave_fps_room: bool) -> None:
        """Create the panel, hidden until show()."""
        super().__init__(parent=camera.ui)
        self.settings = settings
        right = window.top_right.x - MARGIN
        top = window.top_right.y - MARGIN - (FPS_ROOM if leave_fps_room else 0.0)
        self.position = (right - settings.width, top)
        self.background = Entity(
            parent=self, model="quad", origin=(-0.5, 0.5), color=BACKGROUND, z=1
        )
        self._texts: list[Entity] = []
        self._height = 0.0
        self.enabled = False

    def show(self, content: InspectorContent) -> None:
        """Replace the panel's text and show it."""
        for entity in self._texts:
            entity.parent = None
            entity.disable()
        self._texts.clear()
        scale = self.settings.text_scale
        step = LINE_HEIGHT * scale
        inner = self.settings.width - 2 * PADDING
        value_x = PADDING + inner * LABEL_SHARE
        y = -PADDING
        self._text(content.title, PADDING, y, scale * 1.2)
        y -= step * 1.2
        self._text(content.position, PADDING, y, scale, color.light_gray)
        y -= step * 1.5
        for row in content.politics:
            y = self._row(row, value_x, y)
        y -= step * 0.5
        for row in content.layers:
            y = self._row(row, value_x, y)
        self._height = -y + PADDING
        self.background.scale = (self.settings.width, self._height)
        self.enabled = True

    def hide(self) -> None:
        """Hide the panel."""
        self.enabled = False

    def contains(self, x: float, y: float) -> bool:
        """Whether a UI point (e.g. the mouse) is over the shown panel."""
        if not self.enabled:
            return False
        left, top = float(self.x), float(self.y)
        return (
            left <= x <= left + self.settings.width and top - self._height <= y <= top
        )

    def _row(self, row: InspectorRow, value_x: float, y: float) -> float:
        """Draw a label, value and optional note; return the next row's y."""
        scale = self.settings.text_scale
        step = LINE_HEIGHT * scale
        self._text(row.label, PADDING, y, scale, color.light_gray)
        self._text(row.value, value_x, y, scale)
        y -= step
        if row.note:
            self._text(row.note, value_x, y, scale * 0.8, color.gray)
            y -= step * 0.85
        return y

    def _text(
        self,
        text: str,
        x: float,
        y: float,
        scale: float,
        text_color: color.Color = color.white,
    ) -> None:
        self._texts.append(
            Text(
                parent=self,
                text=text,
                x=x,
                y=y,
                scale=scale,
                origin=(-0.5, 0.5),
                color=text_color,
            )
        )
