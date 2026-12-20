"""
A north arrow, bottom left, shown while the view is rotated (DD-009 D7).
"""

from ursina import Entity, Mesh, Text, camera, color, window

MARGIN = 0.07
SIZE = 0.035
# Headings this close to north up count as north up.
NORTH_UP_TOLERANCE_DEG = 0.5


class NorthArrow(Entity):  # type: ignore[misc]
    """An arrow and "N" that point to north on screen."""

    def __init__(self, label: str) -> None:
        """Create the arrow, hidden until the view turns."""
        super().__init__(parent=camera.ui)
        self.position = (window.bottom_left.x + MARGIN, window.bottom_left.y + MARGIN)
        Entity(
            parent=self,
            model="circle",
            scale=SIZE * 3.6,
            y=SIZE * 0.35,
            color=color.rgba(0.08, 0.08, 0.08, 0.6),
            z=1,
        )
        self.arrow = Entity(
            parent=self,
            model=Mesh(
                vertices=[
                    (0, SIZE, 0),
                    (-SIZE * 0.45, -SIZE * 0.6, 0),
                    (0, -SIZE * 0.3, 0),
                    (SIZE * 0.45, -SIZE * 0.6, 0),
                ],
                triangles=[(0, 1, 2), (0, 2, 3)],
            ),
            color=color.white,
            double_sided=True,
        )
        self.label = Text(
            parent=self, text=label, origin=(0, -0.5), y=SIZE * 1.1, scale=0.9
        )
        self.enabled = False

    def show(self, heading_deg: float) -> None:
        """Point to north for a view whose screen top faces heading_deg."""
        off = min(heading_deg % 360.0, 360.0 - heading_deg % 360.0)
        self.enabled = off > NORTH_UP_TOLERANCE_DEG
        # North sits heading_deg anticlockwise from the screen's top.
        self.rotation_z = -heading_deg
