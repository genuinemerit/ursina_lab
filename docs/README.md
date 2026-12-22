# Saskan Grid Documentation

For what Saskan Grid is and how its grid is designed, see the [project README](../README.md).

## Status

- Done: cube-coordinate hex math (DD-002); grid geometry: flat-top directions, edge and corner addresses, hex ↔ km layout, grid size and extent in `grid.toml` (DD-003)
- Done: property registry, layers and time; a 12 x 12 test-bed dataset loaded from TOML and checked against JSON Schemas (DD-004)
- Done: polities (land → region → province) with memberships over time, districts, `ref` / `refs` layers, and queries for who holds a tile on day N (DD-005)
- Done: grid rendering: the test bed drawn from above, coloured by any layer on any day, with keys to switch layer (Tab) and step days (`]` / `[`), a legend, and display text from an English glossary (DD-006)
- Done: polity borders derived from the polity layer and memberships: land, region and province lines, soft lines for loose polities, hatching for claims; `b` toggles them, Ctrl+W quits (DD-007)
- Done: tile selection and inspection: hover outline, click to select, and a panel listing the tile's polities and every layer's value, source and dates on the day shown; Escape clears (DD-008)
- Done: camera controls: zoom toward the cursor, pan by dragging or arrow keys, rotate and tilt around the screen centre, reset; a north arrow, and a help panel of all keys (`h`) (DD-009)
- Done: reference underlay: the Inkarnate map drawn under the grid, aligned by its source entry (scale re-measured: 0.641 km/px); `u` steps the tile opacity; the camera can roam the whole map (DD-010)
- Done: full-map scratch dataset: about 2,100 L0 tiles over the whole reference map, empty layers ready for imports; the app opens on it, and `--dataset testbed` opens the test bed (DD-011)
- Done: land/water import: `saskan-import-land-water` reads the Inkarnate map and fills the scratch dataset's `surface` and `water_fraction` for every tile, keeps hand edits from other sources, and writes a review report and preview (DD-012)
- Done: dataset authoring guide and tools: [Guide to Saskan Grid Data](user/data-guide.md); `saskan-check-data` loads every dataset without the 3D app and reports a summary, the first problem, or missing glossary text; VS Code checks data files as you type (DD-013)
- Done: grid levels, a first step down: Page Down on a selected tile shows its patch of about 400 hexes of 2 km (L1), with values handed down from the 40 km tile and the map around it faded; Page Up returns (DD-014)
- Done: distance measuring and tile collecting: a left drag measures km and tiles between two points; Shift+click or Shift+drag collects tiles, and C copies them as a `tiles = [...]` list to the clipboard, the terminal and `imports/collected_tiles.toml` (DD-015)
- Done: config schemas: the four settings files are checked like the data files, as you type in VS Code and at start-up; a misspelt setting is an error (DD-016)
- Done: zones and sea borders: a `zone` level for named areas outside the lands that are not lands (the Krunkinotto, Cushan Wilds), with its own line; territorial waters and open sea explained in the data guide; one underlay, the plain geographic map, with everything else drawn from the data (DD-017)
- Done: geographic underlay and polity border import: the plain geographic map is the one underlay (WebP); importers skip ignore boxes such as the scale bar; `saskan-import-polities` fills the scratch dataset's lands and zones from the lands map, with a report listing tiles to review (DD-018)
- Done: level-aware polity merge and per-import settings: `--settings` picks one import per border map; a regions import refines the lands import's records instead of conflicting, in either order; the scratch dataset has the 10 regions of Saskantinon and Komikol (DD-019)
- Next: to be chosen from the roadmap's Later list

## Contents

- [Roadmap](dd/roadmap.md) - The sequence of detailed designs (DDs)
- [Detailed designs](dd/) - One document per DD: plan, decisions, outcome
- [Architecture decision records](adr/) - Design decisions, listed below
- [References](references/) - labelled Saskan map (PDF), technical links, tooling notes; the map image itself is map data, in `apps/saskan_grid/map_data/references/`
- [Data guide](user/data-guide.md) - Guide to Saskan Grid Data: what the map data files are, how to change and check them, how to extend the data model

## Architecture decision records

- [ADR-001](adr/adr-001-use-cube-coords.md) - Cube coordinates for the hex grid
- [ADR-002](adr/adr-002-separation-of-layers.md) - Layer separation with DTOs (amended: domain models follow ADR-005)
- [ADR-003](adr/adr-003-use-flat-top-hex.md) - Flat-top hex orientation (amended: orientation belongs to the domain)
- [ADR-004](adr/adr-004-jsonschema-dtos.md) - jsonschema with dataclasses (amended: TOML registry first)
- [ADR-005](adr/adr-005-map-data-model.md) - Map data model: layers, catalogs, places, time (amended: `ref` / `refs` kinds, `cultural` category; display text in a glossary)
- [ADR-006](adr/adr-006-multi-scale-grids.md) - Multi-scale grids (amended: first step down, refinement from aggregation)
- [ADR-007](adr/adr-007-import-tooling.md) - Import tooling for external map sources
- [ADR-008](adr/adr-008-people-and-polities.md) - People and polities on the map (amended: lands, the `polity` layer, districts; how borders are derived)

## Working on the code

Code is in `apps/saskan_grid/`, in four layers: `domain/` (hex math, layout, map models), `data/` (schemas, repositories), `presentation/` (Ursina) and `infrastructure/` (TOML config). Start the app with `tools/run/run_saskan_grid` (works from any folder and sets up the Python environment if needed), or `poetry run saskan-grid` from the project root; commands for tests and linters are in [CLAUDE.md](../CLAUDE.md).
