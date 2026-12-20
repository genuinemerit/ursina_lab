# DD-011: Full-Map Scratch Dataset

**Status:** Done — 20-Dec-2026
**Type:** Feature - Data, Infrastructure (config, entry point), Presentation (start layer)
**Branch:** `develop`
**Design:** ADR-006 (L0 grid over the whole map), ADR-007 (underlay and imports), DD-010 (underlay)

---

## Overview

See the full-size L0 grid laid over the whole Inkarnate map, not only the 12 × 12 test bed:

- a new **scratch dataset** whose extent is the reference image (about 1,970 × 1,480 km, wider than tall): about **57 columns × 37 rows ≈ 2,100 tiles of 40 km**, with the same underlay;
- it starts with **empty** `surface` and `water_fraction` layers, for the land/water import (DD-012) to fill; every tile reads "No data" until then;
- the app **opens on the scratch dataset**; `--dataset testbed` opens the test bed;
- tests load the test bed **explicitly**, so they no longer depend on what `app.toml` names.

The scratch dataset is not canon: it is for looking, importing and refining (the editor workflow noted in DD-010 planning).

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | `map_data/scratch/`: `dataset.toml` (level L0, extent = the image extent rounded outward, `underlay = "source.saskan_map"`, notes "scratch, not canon"), its own `sources.toml` (`source.saskan_map` with the DD-010 alignment, and `source.scratch`), `layers/surface.toml` and `layers/water_fraction.toml` with no records | The grid covers exactly the map; sources are per dataset, so the alignment entry is repeated. |
| D2 | A layer file may have **no records** (`records = []`); the schema's `minItems: 1` on `records` is dropped | "This layer exists here but holds nothing yet" is a real state for imports and authoring. |
| D3 | **Start layer fallback**: if `[view] layer` is not in the dataset, the first of the dataset's layers in registry order is shown; a dataset with no layers at all is still an error | One `display.toml` serves both datasets. |
| D4 | **Choosing the dataset**: `app.toml` names `scratch`; `saskan-grid --dataset NAME` (also through `tools/run/run_saskan_grid`) overrides it; `load_configured_map` / `load_configured_dataset` take an optional `dataset` | The full map is what to look at now; the test bed stays one flag away. |
| D5 | Tests that use the real map data load `dataset="testbed"` | Tests stay about the test bed whatever `app.toml` says. |
| D6 | No hex-size change (40 km), and no test-bed polities or other data copied into the scratch dataset | Borders and other layers appear when a dataset has them; the scratch data comes from imports and editing. |

## Tasks

- [x] Scratch dataset files (D1); layer schema change (D2), with a loader test for an empty layer.
- [x] Start layer fallback (D3), with tests.
- [x] `dataset` override in the loaders; `--dataset` argument in `main`; `app.toml` → `scratch` (D4); tests on the test bed (D5); a test that the scratch dataset loads, covers the image and has about 2,100 tiles.
- [x] Look at it in the app: whole map, `u` opacity steps, hover and inspector on the large grid; startup time and frame rate.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules.
- [x] Docs: roadmap (renumbered), CLAUDE.md, READMEs; this document → Done with an outcome section.

## Out of scope

- Any data in the scratch dataset (DD-012 imports land and water)
- A dataset editor
- Other grid levels or hex sizes

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- `saskan-grid` opens the full-size grid over the whole map; `saskan-grid --dataset testbed` opens the test bed as before.
- The grid stays responsive (hover, `u`, camera) with about 2,100 tiles.

## Outcome

- 536 tests pass (535 before; the test-bed tests now name their dataset, the removed "start layer not in the dataset" error case became a fallback test, and the scratch dataset has its own test). The changed pure code is at 100% coverage. black, mypy (strict), pylint (10.00) and the doctests are clean.
- **The scratch dataset has 2,081 tiles** (57 columns by 37 rows, less the half-rows at the edges), covering the whole image. It starts on `water_fraction`, the first of its layers in registry order (D3).
- **Measured with 2,081 tiles:**
  - the scene builds in about 1.4 s;
  - frames take about 16 ms (60 fps, the screen's refresh limit), with hover picking every frame;
  - a day step takes about 47 ms.
- **Checked on screen:**
  - the DD-008 picking round trip passes for a sample of 270 tiles across the map;
  - screenshots show the whole grid over the map at 100% and 60% tile opacity, and a tilted close-up with a tile selected at 30%;
  - `saskan-grid` and `saskan-grid --dataset testbed` both start cleanly.

Notes:

- At 100% tile opacity, the scratch dataset shows an all-grey "No data" grid until DD-012 fills its layers; `u` reveals the map.
- The hex centres must lie inside the extent, so a thin band of the image shows beyond the half-hexes along the top and bottom edges.

