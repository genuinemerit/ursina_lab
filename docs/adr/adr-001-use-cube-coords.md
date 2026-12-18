# ADR-001: Use Cube Coordinates for Hex Grid

Status: Approved 10-Jan-2026

Context:
Hexagonal grids can be represented using several coordinate systems:

Offset coordinates (row, col) - intuitive but math is complex
Axial coordinates (q, r) - compact, 2D representation
Cube coordinates (x, y, z where x+y+z=0) - redundant but elegant math

For a tile inspector that will need distance calculations, neighbor finding, and potentially pathfinding, the coordinate system choice impacts code complexity and maintainability.
Decision:
Use cube coordinates (x, y, z) with the constraint that x + y + z = 0.

Rationale:

Simpler algorithms: Distance = (|x1-x2| + |y1-y2| + |z1-z2|) / 2
Trivial neighbor finding: Six neighbors are simple axis movements
Rotation and reflection: Clean transformations using coordinate swaps
Future-proofing: If we add pathfinding or range queries, cube coordinate algorithms are well-documented
Industry standard: Red Blob Games canonical reference uses cube coordinates as primary system

Consequences:

Positive: Clean, readable hex math functions; easy to test
Positive: Well-documented algorithms available
Negative: Slight storage overhead (3 values vs 2)
Negative: Must maintain invariant (x+y+z=0) in all operations
Mitigation: Enforce invariant in the HexCoord constructor (an immutable dataclass validated in `__post_init__`); arithmetic returns new HexCoord values, so every result is checked

References:

Red Blob Games - Hexagonal Grids

## Amendment (18-Dec-2026): Coordinates are named q, r, s

**Context:** Hexes are laid out in a world km frame whose axes are named x (east) and y (north) (ADR-006). Cube axes are not those axes, so `hex.y` beside `point.y_km` invites errors.

**Decision:** `HexCoord` fields are `(q, r, s)` with `q + r + s = 0`, as in Red Blob Games. The cube system and all formulas above are unchanged; read x, y, z as q, r, s. Distance = (|q1-q2| + |r1-r2| + |s1-s2|) / 2.
