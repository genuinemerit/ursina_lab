"""
A measured line with its length (DD-015 D3, D4).

The line lies on the map, drawn like the selection marks: no depth test, in
Panda3D's "fixed" bin, a dark edge (slot 52) under a light line (slot 53).
The end dots and the label are UI elements, placed each frame where the
ends show on screen, so they keep their size at any zoom.
"""

from ursina import Entity, Mesh, Text, camera, color

from saskan_grid.domain.models.grid import WorldPoint
from saskan_grid.presentation.camera.map_camera import screen_point
from saskan_grid.presentation.measure import Measurement
from saskan_grid.presentation.scene import scene_point
from saskan_grid.presentation.style import LineStyle, MeasureSettings

EDGE_SLOT = 52
LINE_SLOT = 53
# The dark rim around each end dot, as a multiple of the dot's size.
DOT_RIM = 1.6
# Label offset from the end point, in UI units.
LABEL_OFFSET = (0.02, 0.02)
# UI depth in front of the inspector and help panels (smaller z is nearer).
FRONT_Z = -0.5


class MeasureView(Entity):  # type: ignore[misc]
    """One measurement on screen, or nothing."""

    def __init__(self, settings: MeasureSettings) -> None:
        """Start with nothing shown."""
        super().__init__()
        self.settings = settings
        self.measurement: Measurement | None = None
        self._lines: list[Entity] = []
        size = settings.dot_size
        self._dots = [
            Entity(
                parent=camera.ui,
                model="circle",
                scale=size * scale,
                color=color.rgba(*style.color),
                z=z,
            )
            for _ in range(2)
            for scale, style, z in (
                (DOT_RIM, settings.edge, FRONT_Z + 0.01),
                (1.0, settings.line, FRONT_Z),
            )
        ]
        self._label = Text(
            "",
            parent=camera.ui,
            scale=settings.text_scale,
            origin=(-0.5, -0.5),
            z=FRONT_Z,
        )
        self.clear()

    def show(self, measurement: Measurement, label: str) -> None:
        """Draw the line and label; replaces any earlier measurement."""
        self._remove_lines()
        self.measurement = measurement
        for style, slot in (
            (self.settings.edge, EDGE_SLOT),
            (self.settings.line, LINE_SLOT),
        ):
            self._lines.append(self._line(measurement, style, slot))
        if label != self._label.text:
            self._label.text = label
            # Ursina sizes a text background when it is made: remake it.
            self._label.create_background(
                color=color.rgba(*self.settings.edge.color[:3], 1.0)  # solid
            )
        self._place()

    def clear(self) -> None:
        """Remove the measurement."""
        self._remove_lines()
        self.measurement = None
        for dot in self._dots:
            dot.enabled = False
        self._label.enabled = False

    def update(self) -> None:
        """Keep the dots and label on the ends as the camera moves."""
        if self.measurement is not None:
            self._place()

    def _place(self) -> None:
        measurement = self.measurement
        if measurement is None:
            return
        ends: tuple[WorldPoint, WorldPoint] = (measurement.start, measurement.end)
        for index, dot in enumerate(self._dots):
            at = screen_point(ends[index // 2])
            dot.enabled = at is not None
            if at is not None:
                dot.x, dot.y = at
        end = screen_point(measurement.end)
        self._label.enabled = end is not None
        if end is not None:
            self._label.x = end[0] + LABEL_OFFSET[0]
            self._label.y = end[1] + LABEL_OFFSET[1]

    def _line(self, measurement: Measurement, style: LineStyle, slot: int) -> Entity:
        entity = Entity(
            parent=self,
            model=Mesh(
                vertices=[scene_point(measurement.start), scene_point(measurement.end)],
                triangles=[(0, 1)],
                mode="line",
                thickness=style.thickness,
            ),
            color=color.rgba(*style.color),
            shader="unlit_shader",
        )
        entity.always_on_top = True
        entity.set_bin("fixed", slot)
        return entity

    def _remove_lines(self) -> None:
        for entity in self._lines:
            entity.parent = None
            entity.disable()
        self._lines.clear()
