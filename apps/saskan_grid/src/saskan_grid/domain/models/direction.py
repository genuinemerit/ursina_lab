"""
Compass names for the sides and corners of a flat-top hex.

A flat-top hex has six sides (edges), facing N, NE, SE, S, SW and NW, and six
corners, pointing NE, E, SE, SW, W and NW. The two enums are kept separate so
that the NE corner (60 degrees) is never confused with the NE edge (30 degrees).

Numbering is chosen so that edge ``i`` runs clockwise from corner ``i - 1`` to
corner ``i``: edge N (0) spans corners NW (5) and NE (0).
"""

from enum import IntEnum


class Direction(IntEnum):
    """Six edge and neighbour directions of a flat-top hex, clockwise from N."""

    N = 0
    NE = 1
    SE = 2
    S = 3
    SW = 4
    NW = 5


class CornerDirection(IntEnum):
    """Six corners of a flat-top hex, clockwise from NE."""

    NE = 0
    E = 1
    SE = 2
    SW = 3
    W = 4
    NW = 5
