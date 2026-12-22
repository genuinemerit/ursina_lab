# ADR-006: Multi-Scale Grids

**Status:** Approved 18-Dec-2026; first step (L0 → L1, patches derived in memory) implemented in DD-014, 22-Dec-2026. Patch storage, generation and L2–L3 are still to come.

## Context

The goal is to zoom from the whole Saskan Lands down to streets, alleys and buildings in a town, village or farm, with two levels in between. Implementation comes later, but some early choices (coordinates, units, keys) are expensive to change afterwards. Hexagons cannot be split exactly into smaller hexagons, so any hierarchy is an approximation.

Approaches considered:

- **Groups of seven** (as in Uber's H3): each finer level is rotated about 19.1°, which breaks flat-top orientation (ADR-003) and compass directions between levels.
- **Hex-shaped blocks of children**: the same fit and rotation problems at most sizes.
- **Independent grids sharing one world frame** (chosen): simple, with no rotation.

## Decision

### 1. World frame in kilometres

- All levels share one continuous frame: **x east, y north, in km**. Km are used for map math and movement rates only, never in game lore.
- The **world origin is fixed once and never moved**. Initial choice: the centre of `apps/saskan_grid/map_data/references/Saskan_map.jpg`.
- Coordinates may be negative, so the world can grow in any direction without renumbering.
- The presentation layer maps world (x, y) to Ursina (x, z), and elevation to Ursina y.

### 2. Levels

A grid level is described by a `GridSpec`: level and hex size (across flats). All levels use flat-top hexes, the same origin and the same orientation, so those are fixed in code rather than stored per level; only the size differs, by a **factor k = 20** between levels. Sizes and extents are read from configuration (`grid.toml`); the table gives the design values. (Clarified 18-Dec-2026, DD-003.)

| Level | Hex across (flat side to flat side) | Hex area | Typical content |
|---|---|---|---|
| L0 Realm | 40 km | ≈ 1,386 km² | County-sized region |
| L1 Regional | 2 km | ≈ 3.5 km² | Village and fields, forest stretch |
| L2 Local | 100 m | ≈ 0.87 ha | Farmstead, town block, field |
| L3 Site | 5 m | ≈ 22 m² | Street, alley, room, part of a building |

### 3. Parents and children

- A child's parent is the parent-level hex containing the child's centre.
- Because k is a whole number, the parent at (q, r) sits exactly on the child at (20q, 20r).
- Each parent has about k² = 400 children; boundary hexes make the count vary slightly.
- A child centre that lies exactly on a parent edge or corner belongs to that edge's or corner's owner (ADR-005 §3).

### 4. One grid per level, stored in patches

- Each level is conceptually one continuous grid over the whole world, so features cross patch boundaries without stitching.
- Storage is sparse. A **patch** is the set of children of one parent hex, keyed by `(level, parent coord)`. Patches exist only where data has been authored or a view needs them. (Filling in all of L1 for L0 would be about a million hexes.)

### 5. Keeping levels consistent

- **Child → parent**: each property's aggregation rule from the registry (ADR-005 §2).
- **Parent → child**: each property declares `inherit`, `split` (extensive quantities, divided by area) or `generate` (procedural).
- **Which value wins**: a value lives at the level where it was authored or imported. Other levels derive from it. Values authored at a finer level override derived ones.
- **Generation is seeded**: seed = hash(level, coord, layer). The same place always produces the same detail; authored overrides are stored on top.

### 6. Features across levels

- Catalog entities (ADR-005) are independent of any grid; each level has its own representation of them.
- A feature can change type with scale. A 1 km-wide river is a line at L0 and an area at L2; a town is a point at L0 and many tiles at L2 and L3.
- Lines are rebuilt at each level: the seeded curve drawn at the parent level is snapped onto child edges or connections. That is why drawn curves must be deterministic and computed in the domain.

### 7. Applies now (single level)

- The domain owns hex ↔ km conversion for a `GridSpec` (see the ADR-003 amendment). There are no global hex-size constants: each level's size and extent come from configuration.
- Layer files and APIs name their grid level, e.g. `grid = "L0"`.
- Every property uses real units and declares its aggregation rule (ADR-005 §2).
- Named features are catalog entries; any procedural detail is seeded.
- **L0 extent**: a rectangle in km covering the current map (about 1,970 × 1,480 km) plus a **margin of about 120 km (3 hexes)** on each side. That is about 64 × 43 ≈ 2,750 hexes. Expansion, expected mainly to the S, SE and SW, enlarges the rectangle; existing coordinates never change.

## Consequences

- **Positive**: Simple integer relationships between levels; no rotation; flat-top everywhere.
- **Positive**: Sparse patches keep storage proportional to what is actually authored.
- **Negative**: Parent outlines are jagged at child level, and the number of children per parent varies slightly.
- **Negative**: Lines must be rebuilt per level, which needs a deterministic curve algorithm in the domain.
- **Deferred**: Level-switching and blending in the renderer, and authoring tools for L1–L3.

## Amendment: first step down (DD-014, 22-Dec-2026)

- **Refinement rule** (§5): until `generate` exists, a property's parent → child rule follows from its aggregation rule: `sum` → `split` (÷ k²), everything else → `inherit`. No registry field is added yet.
- **Patches in memory** (§4): an L1 patch is derived from its L0 tile when viewed and kept for the session. Storing patches, importing at L1 and finer-level overrides are still to come.
- **Exact ties** (§3): parent lookup uses floating-point rounding, so a child centre exactly on a parent edge is not yet assigned to the edge's owner. Each child still has exactly one parent.
- **Renderer** (Consequences, deferred): level switching is by key (Page Down / Page Up) with the coarser level drawn faded around the patch.

