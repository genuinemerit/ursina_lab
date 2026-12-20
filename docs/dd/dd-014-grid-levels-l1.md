# DD-014: Grid Levels — First Step Down (L1)

**Status:** Approved — 20-Dec-2026 (implement after DD-013)
**Type:** Feature - Domain (levels, patches, refinement), Infrastructure (grid config), Presentation (level switching)
**Branch:** `develop`
**Design:** ADR-006 (multi-scale grids), ADR-005 §2 (aggregation rules), DD-008 (selection), DD-009 (camera)

---

## Overview

The first working slice of multi-scale grids: **descend** from an L0 tile (40 km) into its **patch** of L1 tiles (2 km) and **ascend** back, by key.

- L1 is defined in `grid.toml`; the domain gains parent ↔ child functions and **patches** (the L1 children of one L0 tile, about 400 tiles);
- a patch's values are **derived in memory** from the L0 data: nothing is stored at L1 yet;
- **Page Down** descends into the selected tile; **Page Up** ascends. The mouse wheel stays camera zoom;
- while in a patch, the surrounding L0 tiles stay on screen, **faded**, like looking through a magnifying glass.

With only inheritance, a patch shows its parent's values everywhere (one colour per layer); real detail at L1 comes with patch storage and imports in a later DD. This DD proves the chain: levels, patches, derivation, view switching.

Terminology: **zoom** is the camera (wheel, `=` / `-`); **level** is grid resolution; moving between levels is **descend** / **ascend**.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **`[levels.L1]` in `grid.toml`**: `across_flats_km = 2.0`, extent the same as L0's | ADR-006 §2. The extent bounds the whole level; only patches are ever built. |
| D2 | **Parent and children** (`domain/services/levels.py`): `parent_of(child, child_spec, parent_spec)` = the parent-level hex containing the child's centre; `children_of(parent, parent_spec, child_spec)` = every child-level hex whose parent is that hex, sorted. Works for any two levels with a whole-number size ratio | ADR-006 §3. Children are found by scanning child hexes near (k·q, k·r) and keeping those whose centre falls in the parent; about 400 for k = 20, varying slightly at the edges. |
| D3 | **Refinement rule derived from the aggregation rule**: `sum` → **split** (child value = parent value × child area / parent area, i.e. ÷ k²); `mean`, `mode`, `union` → **inherit**. No new registry field; one is added when `generate` arrives | A total that adds up going up must divide going down; everything else is handed down. All current layers inherit. ADR-006 §5 gets a note. |
| D4 | **A patch is a `Dataset`** at L1: same sources, polities, districts and underlay; extent = the parent hex's bounding box; each layer derived **record by record** from the parent tile's records (same value or split value, same source, same validity), so day stepping works unchanged | The whole view pipeline (colours, HUD, legend, inspector, borders, selection) already works on any `Dataset` and `GridSpec`, so it is reused, not duplicated. |
| D5 | **Keys**: `descend = "page down"` (into the selected tile; nothing happens if no tile is selected or already at L1), `ascend = "page up"` (back to L0; the patch's parent becomes the selected tile). Both in `display.toml` and the help panel | Explicit, as agreed. Selection is the existing way to name a tile. |
| D6 | **Context**: while in a patch, the L0 tiles are still drawn, with the parent tile left out, at a **context opacity** (`[levels] context_opacity = 0.35` in `display.toml`), and the parent hex is outlined. The L1 tiles are drawn just above the plane so their jagged edge overlaps the gap cleanly | The "magnifying glass" feel. If it looks confusing, a sharper edge (an opaque frame or no context) is a settings change, not a redesign. |
| D7 | **Camera**: descending frames the patch (target = parent centre, distance so about 3 parent widths fill the view, configurable); ascending restores the camera as it was before descending. The roam area while in a patch is the parent's neighbourhood | Agreed. Restoring the view keeps your place on the big map. |
| D8 | **What shows at L1**: the HUD names the level ("L1 · 2 km hexes, within [q, r]"); the inspector shows L1 tile coordinates and km; hover and selection work on L1 tiles only (faded L0 tiles are not selectable); tile opacity steps and the underlay work as at L0. Borders are drawn for the shown level only | One level is active at a time; the context is a picture, not a second interactive map. |
| D9 | **Patch cache**: the derived patch is built on descend (about 400 tiles, a few ms) and kept for the session by parent tile | Re-entering a patch is instant; no stale-data risk since L0 does not change while running. |

## Modules

| Module | Contents |
| --- | --- |
| `domain/services/levels.py` | `parent_of`, `children_of`, `refine_rule(definition)`, `patch(dataset, parent, child_spec)` → `Dataset` |
| `infrastructure/config/grid.toml` | `[levels.L1]` |
| `presentation/level_state.py` (pure) | Which level is shown, the parent tile, the saved camera; transitions for descend / ascend |
| `presentation/style.py`, `display.toml`, `display_config.py` | `Action.DESCEND`, `Action.ASCEND`; `[levels]` context opacity and patch framing |
| `presentation/controllers/view_controller.py`, `main.py` | Build L1 views on descend, swap them with the L0 views, fade the L0 grid; restore on ascend |
| `hud_content.py`, `inspector_content.py`, `help_content.py`, glossary | Level line, help entries |

## Tasks

- [ ] `[levels.L1]` in `grid.toml`; tests that L0 and L1 load and that k = 20.
- [ ] `parent_of` / `children_of` with tests: the parent of (20q, 20r) is (q, r); every child's parent is the tile it came from; children of neighbouring parents do not overlap and leave no gaps (property tests with hypothesis); counts close to 400.
- [ ] `refine_rule` and `patch`: inherit and split, records keep source and validity, values on a given day match the parent's (inherit) or parent ÷ k² (split); tests on the test bed.
- [ ] Pure level state with tests (descend needs a selection; ascend restores camera and selection).
- [ ] Settings, keys, help, HUD and inspector text, with tests.
- [ ] Ursina wiring: views swapped on descend / ascend, faded L0 context, parent outline, camera framing; checked by running the app (screenshots in and out of a coastal patch and a test-bed polity patch).
- [ ] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules.
- [ ] Docs: roadmap, CLAUDE.md, READMEs, ADR-006 note (D3, and that §4 storage is still deferred); this document → Done with an outcome section.

## Out of scope

- Storing L1 data, patch files, or importing at L1 (next DD on levels)
- `generate` (seeded detail); L2 and L3
- Descending automatically with camera zoom
- Showing several patches at once, or moving sideways from patch to patch
- Rivers and roads rebuilt per level

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- Page Down on a selected tile shows its L1 patch, about 400 hexes of 2 km, coloured by the same layer and day, with the surrounding L0 tiles faded; Page Up returns to L0 with the same view and that tile selected.
- In a patch: hover, select, inspect, layer and day keys, tile opacity steps and the help panel all work at L1.
