# ADR-003: Use Flat-Top Hex Orientation

**Status:** Approved 10-Jan-2026

**Context:**

Hexagons can be oriented two ways:

- **Pointy-top** (⬢): Vertices point up/down
- **Flat-top** (⬣): Flat edges on top/bottom

The orientation affects:

- Screen space layout (flat-top is wider, pointy-top is taller)
- Coordinate-to-pixel math
- Visual perception (flat-top feels more like "tiles", pointy-top like "cells")

**Decision:**

Use flat-top hexagon orientation for this project.

**Rationale:**

1. **Visual clarity**: Flat-top hexagons read better in landscape-oriented grids
2. **Aesthetic**: Better matches traditional board game feel for tile inspection
3. **Screen real estate**: 12x12 grid fits better horizontally with flat-top
4. **Ursina default**: Easier to create custom meshes aligned with natural X/Z plane

**Consequences:**

- **Positive**: Natural fit for landscape displays
- **Positive**: Intuitive for users familiar with hex board games
- **Negative**: If we later need portrait layouts, may need reconsideration
- **Note**: ~~Orientation is isolated to presentation layer; domain models are orientation-agnostic~~ Superseded by the amendment below.

**Implementation Note:**

Flat-top hex dimensions:

```python
width = size * 2
height = size * sqrt(3)
```

## Amendment (17-Dec-2026): Orientation belongs to the domain

**Context:** Multi-scale grids (ADR-006) need hex ↔ km conversion and point-in-hex lookup in the domain, which requires a fixed orientation in the world frame. The `Direction` enum from PR-002 also uses pointy-top names (E, W), but a flat-top hex has no east or west neighbour.

**Decision:**

- Flat-top orientation is fixed in the world km frame (x east, y north). The domain owns hex ↔ km layout through a `GridSpec` (ADR-006).
- The presentation layer owns only km ↔ screen/Ursina mapping: world (x, y) → Ursina (x, z), elevation → Ursina y.
- `Direction` uses flat-top names, clockwise from north: **N, NE, SE, S, SW, NW**. The hex math is unchanged; only names and order are corrected.
- Corners are named by compass point too; a flat-top hex has corners at **E** and **W** (used for corner ownership in ADR-005).

