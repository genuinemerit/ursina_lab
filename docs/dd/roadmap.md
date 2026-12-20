# Saskan Grid Roadmap (Detailed Designs)

Work proceeds as a sequence of **detailed designs**, "DD-NNN", each documented in a `dd-NNN-*.md` file in this folder. A DD is planned, reviewed, then implemented and committed to `develop` in one piece. Work too big for one DD is split into separate DDs. This is a carefully managed prototype; DDs are not GitHub pull requests.

Design references: ADR-005 (map data model), ADR-006 (multi-scale grids), ADR-007 (import tooling), ADR-008 (people and polities), and the amendments to ADR-003, ADR-004, ADR-005 and ADR-008.

## DD-001: Project Scaffolding — done

Poetry setup with Ursina dependency
Directory structure
Initial README with project vision
First ADRs (001-004)

## DD-002: Domain Layer - Hex Math — done

Cube coordinate system implementation
Hex math utilities (distance, neighbors, range)
Unit tests for hex calculations
Reference implementation from Red Blob Games

## DD-003: Grid Geometry — Directions, Edges, Corners, World Layout — done

Rename `Direction` to flat-top names N, NE, SE, S, SW, NW (ADR-003 amendment)
Edge and corner addressing with single ownership (ADR-005 §3)
`GridSpec` and hex ↔ km conversion; point-in-hex lookup (ADR-006 §1, §7)
L0 extent: current map plus about 120 km margin; hex size and extent configured in `grid.toml`
Tests for ownership rules and layout round trips

## DD-004: Property Registry, Layers & Time — done

TOML property registry with JSON Schema checking (ADR-004 amendment)
Domain models: i18n tags, time validity, layer definitions and records, source catalog (ADR-007 §3)
"Layer on day N" (`valid_from` / `valid_to`, integer days)
Repository loading the registry and a dataset, with schema and meaning checks
Test-bed dataset (about 12x12 hexes) with geographic layers; data location in `app.toml`

## DD-005: Polities, Districts & Political Layers — done

Polity catalog (land / region / province) with names over time and membership links (ADR-008 §1, amended)
District catalog for named areas outside the hierarchy; `cultural` category
`ref` / `refs` layer kinds; `polity`, `claims` and `districts` layers; reserved `"none"`
"Polity of a tile on day N" at each level; "districts of a tile"
Test bed extended with the Kahila example, two foreign lands and two districts

## DD-006: Grid Rendering — done

Render the dataset's hexes from the domain layout (1 unit = 1 km; world x/y → Ursina x/z), top-down, north up
Colour tiles by any layer on any day; keys to switch layer and step days; HUD with legend
English glossary: display text looked up by i18n tag
`display.toml` for colours, keys and starting view
Set Ursina's `application.asset_folder` to a project folder (it defaults to `.venv/bin` under `poetry run`)

## DD-007: Derived Polity Borders — done

Province, region and land borders drawn on edges where the resolved polity changes between neighbouring tiles (ADR-008 §1)
Line weight by level; soft edges for `loose` polities; hatching for claimed tiles
Add-on: Ctrl+W quits the app (a `quit` key in `display.toml`, default `"control+w"`)

## DD-008: Tile Selection & Inspection — done

Mouse picking (a ray onto the map plane; no colliders)
Hover outline; selected tile outlined and lightly filled (no raise or glow); Escape or a click off the map clears
Inspector panel: the tile's land, region and province and every layer's value on the current day, with source and dates

## DD-009: Camera Controls — done

Zoom toward the cursor (wheel, `=` / `-`); pan by right-drag or arrow keys; rotate and tilt around the screen centre (middle-drag, `q` / `e` / `r` / `f`); `home` resets
North arrow while rotated; help panel listing every key and mouse command (`h` toggles)

## DD-010: Reference Underlay — done

Inkarnate map as an aligned underlay, alignment stored with its source (ADR-007)
Tile opacity steps so the map shows through; camera may roam the whole image

## DD-011: Full-Map Scratch Dataset — done

A scratch dataset covering the whole reference map (about 2,100 L0 tiles), empty layers ready for imports
The app opens on it; `--dataset testbed` opens the test bed

## DD-012: Land/Water Import — done

Land/water importer producing `surface` and `water_fraction` at L0, into the scratch dataset (DD-011)
Import report and source provenance (ADR-007)

## DD-013: Polish & Documentation

User documentation
Code cleanup
Performance review
Distance measuring: "as the crow flies" km between two points, shown as a line with a label; started by a left-button drag (a drag past a few pixels measures, a click still selects) or by a measure-mode key if a drag proves awkward

## Later

Elevation as tile height, once elevation is filled from control points

Elevation control points with inverse-distance fill (ADR-007)
Population rules, settlement patterns and population groups, land and marine (ADR-008)
Migration routes (ADR-008)
River and road networks, drawn as smoothed seeded curves (ADR-005 §4)
Multi-scale levels L1–L3 (ADR-006)
