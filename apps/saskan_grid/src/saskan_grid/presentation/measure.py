"""
The left mouse button's gestures, and measuring (DD-015 D1–D3, D9).

One button does three things: a click selects, a drag measures, and either
with Shift held collects tiles. ``DragTracker`` tells them apart from the
press, the moves and the release; ``Measurement`` holds a measured line and
its label. Nothing here imports Ursina.
"""

import math
from collections.abc import Collection
from dataclasses import dataclass, replace
from enum import StrEnum

from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.grid import GridSpec, WorldPoint
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.services.hex_math import distance
from saskan_grid.domain.services.layout import world_to_hex

# Pixels on screen, x right and y up.
ScreenPoint = tuple[float, float]

# Below this many km the label shows one decimal (D3).
WHOLE_KM_FROM = 10.0


class Gesture(StrEnum):
    """What a press of the left button turned out to be."""

    SELECT = "select"
    MEASURE = "measure"
    COLLECT = "collect"


@dataclass(frozen=True, slots=True)
class DragTracker:
    """
    Follows one press of the left button (D1, D9).

    Attributes:
        threshold_px: How far the mouse must move, held down, to measure.
        start: Where the button went down, or None while it is up.
        anchor: The ground point under the press, where a measurement starts;
            None off the map.
        gesture: What the press is so far: SELECT until the mouse moves past
            the threshold (then MEASURE), or COLLECT from the start with Shift.
    """

    threshold_px: float
    start: ScreenPoint | None = None
    anchor: WorldPoint | None = None
    gesture: Gesture = Gesture.SELECT

    @property
    def pressed(self) -> bool:
        """Whether the button is down."""
        return self.start is not None

    def down(
        self, screen: ScreenPoint, ground: WorldPoint | None, shift: bool
    ) -> "DragTracker":
        """Start a press: a collect if Shift is held, else a click so far."""
        return replace(
            self,
            start=screen,
            anchor=ground,
            gesture=Gesture.COLLECT if shift else Gesture.SELECT,
        )

    def moved(self, screen: ScreenPoint) -> "DragTracker":
        """Turn a click into a measurement once the mouse moves far enough."""
        if self.start is None or self.gesture is not Gesture.SELECT:
            return self
        if math.dist(self.start, screen) > self.threshold_px:
            return replace(self, gesture=Gesture.MEASURE)
        return self

    def up(self) -> tuple["DragTracker", Gesture | None]:
        """End the press; return what it was, or None if none was under way."""
        if self.start is None:
            return self, None
        ended = replace(self, start=None, anchor=None, gesture=Gesture.SELECT)
        return ended, self.gesture


@dataclass(frozen=True, slots=True)
class Measurement:
    """
    A straight line on the map (D2).

    Attributes:
        start: Where the drag began.
        end: Where it is now, or where it ended.
    """

    start: WorldPoint
    end: WorldPoint

    @property
    def distance_km(self) -> float:
        """The straight-line distance."""
        return math.hypot(
            self.end.x_km - self.start.x_km, self.end.y_km - self.start.y_km
        )

    def tiles(self, spec: GridSpec, drawn: Collection[HexCoord]) -> int | None:
        """
        Return the hex distance between the tiles under the ends, or None if
        either end is off the drawn tiles (D6).
        """
        first, last = world_to_hex(spec, self.start), world_to_hex(spec, self.end)
        if first not in drawn or last not in drawn:
            return None
        return distance(first, last)


def measure_label(glossary: Glossary, distance_km: float, tiles: int | None) -> str:
    """
    Return the label, e.g. "412 km · 10 tiles" or "3.4 km" (D3).

    Whole km from 10 km up, one decimal below.
    """
    km = f"{distance_km:.0f}" if distance_km >= WHOLE_KM_FROM else f"{distance_km:.1f}"
    if tiles is None:
        return glossary.text("ui.measure.km", km=km)
    tag = "ui.measure.km_tile" if tiles == 1 else "ui.measure.km_tiles"
    return glossary.text(tag, km=km, tiles=tiles)
