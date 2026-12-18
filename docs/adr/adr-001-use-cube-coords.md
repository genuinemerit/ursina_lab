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
