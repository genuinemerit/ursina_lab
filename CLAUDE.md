# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This repository (`ursina_lab`) holds **Saskan Grid** (`apps/saskan_grid`, package `saskan_grid`): a prototype, built on the Ursina 3D engine, for representing the Saskan Lands on a hexagonal grid. It is intended to be incorporated into the `sask` game later.

**Scope boundary:** this prototype is about representing the Saskan Lands **on a map**. Relationship-heavy lore (relations between peoples, history, affiliations, speaker-dependent names) belongs to a separate lore-graph prototype. Keep catalogs thin and flag drift into lore modelling.

### Current Status

Development follows a numbered sequence of detailed designs, DD-NNN (see `docs/dd/roadmap.md`):

- **Done**: DD-001 (scaffolding), DD-002 (domain hex math), DD-003 (flat-top `Direction` names, `HexCoord(q, r, s)`, edge/corner addressing, `GridSpec` and hex ↔ km layout, grid config in TOML), DD-004 (TOML property registry, `num`/`enum` layers, time validity, sources, dataset loading with JSON Schema and meaning checks, 12x12 test bed), DD-005 (polity catalog land → region → province with memberships, district catalog, `ref`/`refs` kinds, `polity`/`claims`/`districts` layers, `polity_at`/`districts_at` queries), DD-006 (grid rendering: one tile mesh coloured by any layer on any day, outline mesh, HUD with legend, Tab / Shift+Tab and `]` / `[` keys, English glossary, `display.toml`, Ursina asset folder), DD-007 (derived borders: `domain/services/borders.py`, dashed and loose lines, claim hatching, `b` toggle, Ctrl+W quit), DD-008 (tile selection and inspection: `picking.py` mouse ray onto the map plane, `SelectionView` hover/selection outlines, `InspectorPanel` from `inspector_content.py`, shared value text in `labels.py`, Escape clears), DD-009 (camera controls: pure `camera_state.py` orbit state, `CameraController`, `apply_camera`/`mouse_ray` in `camera/map_camera.py`, north arrow, help panel from `help_content.py`, `Action`-keyed `KeySettings`), DD-010 (reference underlay: `ImageAlignment` on source entries, `domain/services/alignment.py`, `Dataset.underlay`, `UnderlayView`, tile opacity steps on `u`, camera roams the image), DD-011 (full-map `scratch` dataset of about 2,100 tiles with `surface` / `water_fraction` layers; `--dataset` override; tests load `testbed` explicitly), DD-012 (land/water import: `infrastructure/importers/` (`land_water.py` mask and per-tile water share, `layer_writer.py` readable layer TOML, `report.py`, `run_land_water.py` command), settings in `import_land_water.toml`, report and preview in `map_data/scratch/imports/`; re-imports replace only the image source's records), DD-013 (dataset authoring: `docs/user/data-guide.md`, the guide to hand-editing map data; `infrastructure/data_check.py` report and `run_check_data.py` command; schemas carry no `$id` so Even Better TOML can apply them), DD-014 (grid levels, first step down: `[levels.L1]` 2 km in `grid.toml`; `domain/services/levels.py` (`parent_of`, `children_of`, `refine_rule`, `patch`: an L1 `Dataset` derived in memory, sum → split, else inherit); pure `presentation/level_state.py` (descend / ascend, `patch_view` framing); `controllers/level_switcher.py` swaps per-level `Level` views (frames, grid, selection); Page Down / Page Up; faded L0 context; `[levels]` in `display.toml`), DD-015 (distance measuring and tile collecting: pure `presentation/measure.py` (`DragTracker` click / drag / Shift gesture, `Measurement`, label) and `presentation/collect.py` (`TileCollection`: toggle, paint, copied flag); `MeasureView`, `CollectionView`; selection on button-up; Escape clears the measurement, then the selection; C / Shift+C copy / clear via `infrastructure/tile_export.py` (clipboard command, terminal, `<dataset>/imports/collected_tiles.toml`); shared `tile_lines` in `data/repositories/toml_text.py`; `[measure]` / `[collect]` in `display.toml`), DD-016 (config schemas: `infrastructure/config/schemas/*.schema.json` check the four config files through the shared `check_toml`, unknown keys rejected; loaders keep only registry / dataset / cross-field checks; `#:schema` lines in the config files), DD-017 (zones and sea borders: `PolityLevel.ZONE`, standing alone; border order land, zone, region, province, a loose zone softening a land border; `[borders.zone]`; the inspector shows only the zone row on zone tiles; Krunkinotto is a zone; one underlay, the plain geo map), DD-018 (geo underlay and polity import: `Saskan_geo_only_map.webp` is `source.saskan_map`, read with Pillow in `UnderlayView`; `ImageAlignment.ignore_px` boxes skipped by importers via `importers/pixels.py`; `importers/files.py` shares the command runner and safe file writing; `saskan-import-polities` (`polities.py` line mask, barriers, scanline fill from seeds, majority per tile, neighbours fill label tiles; `polity_report.py`; `run_polities.py`; settings and seeds in `import_polities.toml`); hand-written `scratch/polities.toml`), DD-019 (level-aware polity merge: `merge` takes an optional judge (`Outcome` same / narrower / broader / conflict); `polity_judge` from `politics.within` moves a tile from another source's undated broader record (land) to the import (region); `saskan-import-polities --settings NAME` (bare name in `infrastructure/config/` or a path; report `imports/<stem less import_>.md`); `import_polities_regions.toml`; the 10 scratch regions with memberships; polity layer records sorted by source, then value; testbed Komikols names)
- **Next**: to be chosen from the roadmap's Later list
- `presentation/`: pure modules (`scene.py`, `coloring.py`, `labels.py`, `hud_content.py`, `inspector_content.py`, `help_content.py`, `picking.py`, `camera_state.py`, `frame.py`, `view_state.py`, `style.py`; no Ursina imports, fully tested) and thin Ursina modules (`entities/`, `camera/`, `controllers/`; checked by running the app, not unit-tested).
- `infrastructure/config/` holds `grid.toml`, `import_land_water.toml`, `import_polities.toml` and `import_polities_regions.toml` (importer settings), `app.toml` (map data, `[ursina]` asset folder, `[i18n]` language, `[clipboard]` command) and `display.toml` (starting view, keys, colours, camera, layer styles) with their loaders; `infrastructure/map_data.py` loads the configured map (registry, dataset, glossary).

## Environment

- Python 3.14 (system default); `requires-python = ">=3.12,<3.15"`
- Poetry 2.x with PEP 621 `[project]` metadata in `pyproject.toml`
- Virtualenv is in-project at `.venv/` (user's global Poetry config)

## Commands

```bash
# Install dependencies (creates .venv/)
poetry install

# Run the app (or: tools/run/run_saskan_grid, from any folder; runs poetry install if needed)
poetry run saskan-grid
poetry run saskan-grid --dataset testbed   # another dataset folder than app.toml names

# Import land and water from the underlay image into a dataset (DD-012)
poetry run saskan-import-land-water [--dataset scratch] [--dry-run]   # or tools/dev/import_land_water

# Import polity areas from the lands map into a dataset (DD-018)
poetry run saskan-import-polities [--dataset scratch] [--dry-run]     # or tools/dev/import_polities
poetry run saskan-import-polities --settings import_polities_regions  # the regions map (DD-019)

# Check map data without the 3D app: summary, first error, missing glossary tags (DD-013)
poetry run saskan-check-data [--dataset testbed]   # or tools/dev/check_data, from any folder

# Run all tests (coverage settings live in pyproject.toml)
poetry run pytest
poetry run pytest --cov --cov-report=term-missing

# Format / type-check / lint
poetry run black .
poetry run isort .                      # import order, black-compatible (settings in pyproject.toml)
poetry run mypy                         # app and tests, configured in pyproject.toml
poetry run pylint saskan_grid apps/saskan_grid/tests

# Optional: activate the venv in the current shell
source poetry_activate                  # wraps `poetry env activate`
```

## Architecture

### Repository Structure

- `apps/saskan_grid/src/saskan_grid/` - App code, in src layout
- `apps/saskan_grid/tests/` - Tests, mirroring the layer layout
- `apps/saskan_grid/map_data/` - Map data (project content, not code): `registry.toml` (layer definitions), `glossary/<language>.toml` (display text by tag) and one folder per dataset (`dataset.toml`, `sources.toml`, optional `polities.toml` and `districts.toml`, `layers/<layer>.toml`, `imports/` for import reports and previews). `references/` holds reference images from Inkarnate, aligned through their source entries: `Saskan_geo_only_map.webp` (the underlay), `Saskantinon_and_neighbors.webp` (the lands map) and `Saskan_regions.webp` (the regions map), for the polity import, and `Saskan_map.jpg` (the labelled map). `app.toml` names the active dataset (currently `scratch`, the full-map dataset; `testbed` is the 12 x 12 test bed that tests use, always loaded by name). Each file has a `#:schema` comment pointing at `src/saskan_grid/data/schemas/`
- `docs/` - All documentation; none inside `apps/`:
  - `docs/README.md` (index and status)
  - `docs/dd/` - detailed designs: `roadmap.md` (the DD sequence) and `dd-NNN-*.md`
  - `docs/adr/` - architecture decision records
  - `docs/references/` - labelled Saskan map (`saskan_map.pdf`), technical links, tooling notes
  - `docs/user/` - user docs (placeholder)
- `tools/` - Holding place for bash, Python or other scripts that automate one-off tasks and live outside the app: `tools/dev/` (development tasks), `tools/run/` (running and operating tasks). Not part of the `saskan_grid` package
- Root `README.md` describes Saskan Grid and its grid design for readers; no install or dev commands there

### Layered Architecture

Strict layer separation (see ADR-002):

1. **Domain Layer** (`domain/`) - Pure Python: hex math, layout, map models and queries
2. **Data Layer** (`data/`) - JSON schemas, repositories that load TOML map data (DTOs and translators deferred until persistence or a network boundary needs them; ADR-004 amendment)
3. **Presentation Layer** (`presentation/`) - Ursina entities, controllers, camera
4. **Infrastructure** (`infrastructure/`) - TOML config, wiring

### Hex Coordinate System

Uses **cube coordinates** `HexCoord(q, r, s)` where q + r + s = 0 (see ADR-001), with **flat-top** hexes (ADR-003). Cube axes are not world axes: world positions are `WorldPoint(x_km, y_km)`. This enables:

- Simple distance calculation: `(|q1-q2| + |r1-r2| + |s1-s2|) / 2`
- Trivial neighbor finding via axis movements
- Clean rotation/reflection transforms

Directions are N, NE, SE, S, SW, NW (clockwise from N); corners are NE, E, SE, SW, W, NW. Each hex owns its N, NE, SE edges and E, W corners; `edge_of()` / `corner_of()` give any side or corner its single address. Layout formulas live in `domain/services/layout.py`.

Reference: <https://www.redblobgames.com/grids/hexagons/>

### Map Data Rules (ADR-005 to ADR-008)

- Data is organized as **layers** (one property over one grid level) plus **catalogs** of named entities; layers reference catalog ids.
- **Real units only** (m, km, km², people, km/day, fractions). Never store per-hex quantities. Each property declares its aggregation rule.
- **Text is always an i18n tag** (e.g. `settlement.byenung.name`), never display text. Display text lives in the glossary, keyed by tag (ADR-005 amendment); a missing tag shows as itself.
- **Time is an integer day count**; records carry `valid_from` (inclusive) / `valid_to` (exclusive).
- Places are tiles, edges (each hex owns N, NE, SE) and corners (each hex owns E, W). Rivers run on edges; roads run through tiles; coastlines and drawn shapes are derived, not stored.
- World frame: km, x east, y north, fixed origin at the centre of the reference images (`apps/saskan_grid/map_data/references/`, all 3072 x 2304 on one canvas). Levels L0–L3 are 40 km / 2 km / 100 m / 5 m hexes (k = 20); L0 holds the data, and L1 patches (the children of one L0 tile) are derived from it in memory for viewing.
- Each external source type gets its own importer in `infrastructure/importers/`; project data is the master copy after import.
- Polities: one catalog with levels land (e.g. Saskantinon, Komikol) → region → province, joined by time-limited membership links (a province links to a region or directly to a land), plus standalone zones (named areas outside the lands, e.g. the Krunkinotto, Cushan Wilds). The `polity` layer holds the most specific polity known for a tile (`"none"` = known unclaimed). Water tiles may hold a polity (territorial waters); open sea has no record. Each border map (lands, regions) has its own import; a narrower import refines another source's undated broader record (DD-019). Borders are derived: an edge's border is the first level, in the order land, zone, region, province, at which its two tiles differ; none along coasts, open sea or unmapped tiles; loose if either side is loose (for a land border, a zone on either side counts).
- One underlay only: the plain geographic map. Borders, labels and icons are drawn from the data; other images are import sources.
- Districts: named areas outside the polity hierarchy (hinterlands, cultural or historical areas, official or not) in their own catalog; the `districts` layer (category `cultural`) lets a tile be in several.
- People: named settlements carry population; tiles hold `rural_density`, `settlement_pattern` and `composition` (a mix over population groups), each with a `marine_` counterpart for undersea peoples. Populations are mostly computed from rules (polity defaults × terrain modifiers, tile overrides); unnamed villages are generated, not hand-entered.
- Perspectives (deferred): the base map is canon; optional `viewpoint`-tagged overlays of political records and names come from the lore-graph prototype. The map displays them and never reasons about perception.

## Key Dependencies

- `ursina` 8.x - 3D rendering engine (on Panda3D 1.10.16)
- `jsonschema` - DTO validation
- `pillow` - image reading and filtering for importers
- Dev: `pytest` 9, `pytest-cov`, `hypothesis`, `black`, `isort`, `mypy` (strict), `pylint` 4

## Conventions

- No Makefile - use Poetry scripts only
- Every command-line tool (Poetry script) also gets a bash wrapper in `tools/`, runnable from any folder: `tools/run/` for running the app, `tools/dev/` for development and data work (checks, imports). Wrappers follow `tools/run/run_saskan_grid`: find the project root, `poetry install` if the command is missing, pass arguments through
- Anything likely to be configured is configurable: TOML files under `infrastructure/config/`, read with `tomllib`. The domain receives values and never reads files; only true invariants (world origin, flat-top orientation) are constants
- Work proceeds as detailed designs (DD-NNN): plan and open questions → draft `dd-NNN-*.md` → user review → implement → commit. One DD is implemented as one piece; if it is big enough to split into chunks, make separate DDs instead
- Git: work only on `develop`; commit and push directly to it. No feature branches, no merges to `main`, no GitHub pull requests
- Domain models have no knowledge of files, TOML, JSON or DTOs
- Data files are validated against JSON Schemas in `data/schemas/`, config files against `infrastructure/config/schemas/`; a pattern rule may carry an `errorMessage` that replaces jsonschema's wording
- Presentation layer consumes domain models
- Code and tests must pass black, isort, mypy (strict), and pylint (10.00) cleanly; fixtures used by several test modules live in `tests/shared.py`
- Prefer the simplest design that meets the goal; keep ADRs and design docs well under ~5 pages

## Rendering Notes

- 1 scene unit = 1 km; world (x_km, y_km) → Ursina (x, 0, z). The camera starts straight down, north up, and orbits a ground target (`CameraState`: target, distance, heading, tilt); Ursina rotation is `(90 - tilt, heading, 0)`.
- Every layer draws without configuration (gradients for `num`, generated stable colours for enum values and ids); `display.toml` styles override.
- Lines (outline, borders, hatching) and selection marks are drawn with no depth test, ordered by slot in Panda3D's "fixed" bin (outline 0, selection and collection fill 1, borders from 2, collection outline 48, parent outline 49, hover 50, selection 51, measure line 52–53); this relies on the map being flat. While a patch is shown, the faded L0 grid moves to the "background" bin (tiles 1, outline 2, after the underlay at 0) with no depth write, so the L1 patch draws over it.
- Entities are removed with `entities/discard.py` (Ursina `destroy`, children first), never only hidden or unhooked: Ursina keeps those in `scene.entities` and walks the list every frame.
- Mouse picking casts the camera-lens ray onto the y = 0 plane (`camera.lens.extrude`, then `picking.pick`); there are no colliders.
- The dataset's underlay image is one textured quad in Panda3D's "background" bin with no depth write; tile colours carry the tile opacity as alpha. It is read with Pillow and handed to Ursina's `Texture`, since Panda3D cannot read WebP.
- `apps/saskan_grid/assets/` is Ursina's asset folder, set in `main.py` before `Ursina()` is created.

## Known Harmless Startup Noise

Running the app prints a `SyntaxWarning` from Ursina's own `mesh_importer.py` (upstream bug; it appears only when that file is first compiled) and X11/Panda3D notices (`XFree86-DGA missing`, `iCCP: known incorrect sRGB profile`). These are not project faults.
