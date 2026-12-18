# DD-003: Grid Geometry — Directions, Edges, Corners, World Layout

**Status:** Done — 18-Dec-2026
**Type:** Feature - Domain Layer, Infrastructure (config)
**Branch:** `develop`
**Design:** ADR-003 amendment, ADR-005 §3, ADR-006 §1–2 and §7

---

## Overview

Give the domain a fixed geometry in the world km frame:

- correct the flat-top direction names,
- rename cube coordinates to `(q, r, s)`,
- address every edge and corner exactly once,
- convert between hexes and km with a `GridSpec`,
- read the L0 hex size and extent from a TOML config file.

Mostly domain work, plus a small config loader in infrastructure. No Ursina code, no map data files.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | `HexCoord` fields are **`q, r, s`** (invariant `q + r + s = 0`) | Cube x/y are not world x/y. With the layout below, `r` grows roughly southward, so `hex.y` beside `point.y_km` would invite errors. Matches Red Blob and ADR-006 §3. |
| D2 | `GridSpec(level, across_flats_km)` only | Every level shares the world origin and flat-top orientation, so those are module constants, not fields. |
| D3 | `world_to_hex` resolves exact boundary ties deterministically, **not** by ownership | Floats cannot decide "exactly on an edge". The ownership tie-break in ADR-006 §3 comes with multi-scale work, using exact integer arithmetic on child coordinates. |
| D4 | A hex is in an extent if its **centre** is inside the rectangle | The 120 km margin already covers the map; gives the ≈ 2,750 hexes stated in ADR-006. |
| D5 | Each level's **hex size and extent are configuration**, read from TOML; there are no grid constants in code | Lab rule: anything likely to be configured is configurable. Only true invariants stay in code: the world origin and flat-top orientation. |
| D6 | Config files are **TOML**, read with `tomllib` in `infrastructure/config/` | Project convention (CLAUDE.md). The domain receives a `GridSpec` and an `Extent` and never reads files. |
| D7 | The loader checks the config by hand; no JSON Schema yet | A few numbers need no schema. JSON Schema (ADR-004 amendment) is for the registry and map data in DD-004; config can adopt it if it grows. |

## Geometry

### Directions (edges and neighbours)

`Direction(IntEnum)`, clockwise from north. The vectors are the DD-002 vectors, renamed and reordered.

| Value | Name | Vector `(q, r, s)` | DD-002 name |
| --- | --- | --- | --- |
| 0 | N | (0, −1, +1) | NE |
| 1 | NE | (+1, −1, 0) | E |
| 2 | SE | (+1, 0, −1) | SE |
| 3 | S | (0, +1, −1) | SW |
| 4 | SW | (−1, +1, 0) | W |
| 5 | NW | (−1, 0, +1) | NW |

`opposite(d) = Direction((d + 3) % 6)`.

### Corners

`CornerDirection(IntEnum)`, clockwise from NE, so that **edge `i` runs from corner `i − 1` to corner `i`** (edge N spans corners NW → NE).

| Value | Name | Angle | Offset from centre (R = w/√3) |
| --- | --- | --- | --- |
| 0 | NE | 60° | (R/2, w/2) |
| 1 | E | 0° | (R, 0) |
| 2 | SE | 300° | (R/2, −w/2) |
| 3 | SW | 240° | (−R/2, −w/2) |
| 4 | W | 180° | (−R, 0) |
| 5 | NW | 120° | (−R/2, w/2) |

A separate enum keeps the NE *corner* (60°) apart from the NE *edge* (30°).

### Layout (hex ↔ km)

`w` = across-flats size in km. World frame: x east, y north, origin at the centre of `Saskan_map.jpg`. This is Red Blob's flat-top layout with y flipped to point north.

```text
x_km = (√3 / 2) · w · q
y_km = −w · (q / 2 + r)

q = 2 · x_km / (√3 · w)          (fractional, then cube rounding)
r = −y_km / w − q / 2
```

The N neighbour lies exactly `w` due north; NE lies at (√3/2·w, w/2).

### Ownership (ADR-005 §3)

Edges: each hex owns **N, NE, SE**. Corners: each hex owns **E, W**. Any other address maps to its owner:

| Asked for | Canonical address |
| --- | --- |
| edge S / SW / NW of `h` | `Edge(neighbor(h, d), opposite(d))` |
| corner NE of `h` | `Corner(neighbor(h, NE), W)` |
| corner SE of `h` | `Corner(neighbor(h, SE), W)` |
| corner SW of `h` | `Corner(neighbor(h, SW), E)` |
| corner NW of `h` | `Corner(neighbor(h, NW), E)` |

Adjacency of owned places:

| Place | Tiles | Corners / edges |
| --- | --- | --- |
| `Edge(h, N)` | h, N(h) | corners `Corner(NW(h), E)`, `Corner(NE(h), W)` |
| `Edge(h, NE)` | h, NE(h) | corners `Corner(NE(h), W)`, `Corner(h, E)` |
| `Edge(h, SE)` | h, SE(h) | corners `Corner(h, E)`, `Corner(SE(h), W)` |
| `Corner(h, E)` | h, NE(h), SE(h) | edges `Edge(h, NE)`, `Edge(h, SE)`, `Edge(SE(h), N)` |
| `Corner(h, W)` | h, NW(h), SW(h) | edges `Edge(NW(h), SE)`, `Edge(SW(h), NE)`, `Edge(SW(h), N)` |

### L0 extent

Map: 3072 × 2304 px at 0.643 km/px ≈ 1,975 × 1,481 km. Adding 120 km on each side gives:

an L0 extent of x −1108 to +1108 km and y −861 to +861 km, about 64 × 43 ≈ 2,750 hexes. A quick check of the layout below gives **2,741**; a test fixes the exact count.

## Configuration

The hex size and extent ship in `src/saskan_grid/infrastructure/config/grid.toml`. Settings are keyed by level, so later levels need no format change:

```toml
# Saskan Grid grid configuration.
# Distances are km in the world frame
# (x east, y north, origin at the centre of docs/references/Saskan_map.jpg).

[levels.L0]
# Hex size, flat side to flat side.
# WARNING: changing this renumbers every hex; existing map data
# keyed by hex coordinates would no longer line up.
across_flats_km = 40.0

# Rectangle of hexes that exist at this level (hex centre inside).
# Enlarging it never changes existing hex coordinates.
[levels.L0.extent]
min_x_km = -1108.0
min_y_km = -861.0
max_x_km = 1108.0
max_y_km = 861.0
```

## Tasks

### 1. Rename (DD-002 code)

- [x] `HexCoord(x, y, z)` → `HexCoord(q, r, s)`; repr `HexCoord(q, r, s)`; update `hex_math` and both test files.
- [x] Move `Direction` to `domain/models/direction.py`, renamed per the table; add `CornerDirection`.
- [x] `DIRECTION_VECTORS` reordered; add `opposite()`.
- [x] `in_range` spirals from N: start at `N · ring`, walk SE, S, SW, NW, N, NE.
- [x] `domain/services/__init__.py` keeps re-exporting `Direction`.

### 2. Places

- [x] `domain/models/places.py`: frozen dataclasses `Edge(hex, direction)` (rejects anything but N, NE, SE) and `Corner(hex, side)` (rejects anything but E, W).
- [x] `domain/services/places.py`:
  - `edge_of(hex, Direction) -> Edge`, `corner_of(hex, CornerDirection) -> Corner`
  - `tile_edges(hex)` (6, in `Direction` order), `tile_corners(hex)` (6, in `CornerDirection` order)
  - `edge_tiles(edge)` (2), `edge_corners(edge)` (2, clockwise around the owner)
  - `corner_tiles(corner)` (3), `corner_edges(corner)` (3)

### 3. Layout

- [x] `domain/models/grid.py`:
  - `GridSpec(level: str, across_flats_km: float)`, which rejects size ≤ 0
  - `WorldPoint(x_km, y_km)`
  - `Extent(min_x_km, min_y_km, max_x_km, max_y_km)`, which rejects min > max
- [x] `domain/services/layout.py`:
  - `hex_to_world(spec, hex) -> WorldPoint`
  - `world_to_hex(spec, point) -> HexCoord` (cube rounding; tie behaviour per D3 in the docstring)
  - `corner_to_world(spec, corner) -> WorldPoint`
  - `hexes_in_extent(spec, extent) -> list[HexCoord]`, ordered by q, then r

### 4. Config

- [x] `infrastructure/config/grid.toml` as above.
- [x] `infrastructure/config/grid_config.py`:
  - `GridLevel(spec: GridSpec, extent: Extent)`, a frozen dataclass
  - `load_grid_level(level: str, path: Path | None = None) -> GridLevel`. It reads the shipped `grid.toml` by default (via `importlib.resources`), or `path` if given.
  - A missing file, missing level, missing or non-numeric field, size ≤ 0, or min > max raises `ValueError` naming the file and the field.

### 5. Tests

- [x] Existing DD-002 tests pass after the rename.
- [x] Directions: each vector is a unit step; `opposite` pairs sum to zero; `in_range` order starts at N.
- [x] Ownership (Hypothesis over random hexes):
  - `edge_of(h, d) == edge_of(neighbor(h, d), opposite(d))` for all `d`
  - all three tiles of a corner give the same `Corner`
  - over a radius-10 region: no duplicate edges or corners; counts match the region's edges and corners
  - `Edge` and `Corner` reject non-owned directions
- [x] Adjacency: `edge_tiles`, `edge_corners`, `corner_tiles` and `corner_edges` agree with each other (e.g. every edge of a corner lists that corner among its corners).
- [x] Layout:
  - `world_to_hex(hex_to_world(h)) == h`
  - any point within the inradius (w/2) of a centre maps to that hex
  - each neighbour's centre is at distance `w` in its compass direction
  - `corner_to_world` gives the same point from each of a corner's three tiles
  - distance from centre to corner is `R`
- [x] Extent: every listed centre is inside; no hex just outside is listed.
- [x] Config (`tests/infrastructure/`, new): the shipped file loads as L0 at 40 km with 2,741 hexes; a custom file via `path` is honoured (different size and extent); each error case raises `ValueError`.
- [x] black, mypy (strict), pylint 10.00; coverage of new modules 100%.

### 6. Docs

- [x] ADR-001: amendment — fields are `(q, r, s)`.
- [x] ADR-006 §2 and §7: clarify that `GridSpec` holds only level and size; origin and orientation are fixed; sizes and extents are read from config (the table gives the design values).
- [x] CLAUDE.md: coordinate names; status (DD-003 done, DD-004 next); convention "anything likely to be configured is configurable, in TOML files under `infrastructure/config/`; the domain never reads files".
- [x] READMEs and roadmap: mark DD-003 done.
- [x] This document: status → Done, with any deviations noted.

## Out of scope

- Parent/child lookup and the ownership tie-break for exact boundaries (multi-scale)
- Levels L1–L3 beyond the k = 20 note in ADR-006. When they are added, the loader must check that each level's size divides its parent's by a whole number (ADR-006 §3).
- Rendering (DD-006); km ↔ Ursina mapping stays in presentation
- Layers, catalogs and data files (DD-004, DD-005)

## Acceptance criteria

- All tasks above checked; full test suite passes; linters clean.
- Every edge and corner in a test region has exactly one address, reachable from every adjacent hex.
- The shipped L0 extent yields ≈ 2,750 hexes, with the exact number recorded in this document: **2,741**.
- Editing `grid.toml` changes the hex size or extent with no code change.

## Outcome

- 125 tests pass (56 from DD-002, renamed, plus 69 new); 100% coverage of all domain and config modules. black, mypy (strict) and pylint (10.00) clean. Docstring examples verified with doctest.
- L0: 40 km hexes, extent x ±1108 km, y ±861 km: **2,741 hexes**.

Small additions and choices made during implementation:

- `GridSpec.circumradius_km` (centre-to-corner distance) and `Extent.contains(point)`.
- `GridSpec` also rejects an empty level name and a non-finite size; `Extent` rejects non-finite bounds and allows a zero-size rectangle.
- `corner_tiles` returns the owner first, then its neighbours in directions `i` and `i + 1`; `corner_edges` returns the owner's two sides, then the edge between the two neighbours.
- The ownership tests use an independent geometric oracle (corner positions from trigonometry) rather than the code under test.
- ADR-006 §2 and §7 were clarified in place, marked with the date, rather than by a separate amendment section.

