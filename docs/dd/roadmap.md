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

Polity catalog (land / region / province; zones from DD-017) with names over time and membership links (ADR-008 §1, amended)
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

## DD-013: Dataset Authoring Guide & Tools — done

A guide to the map data (`docs/user/data-guide.md`): what lives where, how each part is meant to work, record types, finding tiles, making and checking a change, extending the data model, help from scripts and AI
A `saskan-check-data` command (loads datasets without the 3D app; summary, first error, missing glossary tags); data files checked in VS Code as you type

## DD-014: Grid Levels — First Step Down (L1) — done

First working slice of multi-scale grids (ADR-006): L1 (2 km hexes) defined in `grid.toml`
Parent ↔ child hex functions in the domain (parent of a hex, children of a hex, a patch)
Coarse-to-fine rule derived from each property's aggregation rule (sum → split, otherwise inherit)
An L1 patch derived in memory from L0 values; the surrounding L0 tiles stay on screen, faded
Page Down descends into the selected tile's patch, Page Up ascends back to L0 (camera "zoom" stays the mouse wheel)

## DD-015: Distance Measuring & Tile Collecting — done

"As the crow flies" km between two points: a left-button drag (past a few pixels) measures, a click still selects
A line with a km and tile-count label that stays until the next measurement or Escape
Collecting tiles with Shift+click or Shift+drag on the whole map; C copies them as a `tiles = [...]` list (clipboard, terminal and a file)

## DD-016: Config Schemas — done

JSON Schemas for the configuration files (`display.toml`, `app.toml`, `grid.toml`, `import_land_water.toml`), as the data files already have
Loaders keep only the checks a schema cannot make; VS Code checks and completes config files as you type

## DD-017: Zones, Sea Borders and the One-Underlay Rule — done

A `zone` polity level for named areas outside the lands that are not lands (the Krunkinotto, Cushan Wilds), with its own border line
Water tiles may hold a polity (territorial waters); open sea has no record; lands may run past the map edge
One underlay: the plain geographic map; borders, labels and icons are drawn from the data, and other images are import sources

## DD-018: Geographic Underlay and Polity Border Import — done

The plain geographic map becomes the one underlay, read with Pillow (WebP); ignore boxes on image sources keep the scale bar out of imports
The land/water import re-run on the geo map, reporting tiles changed
`saskan-import-polities`: border lines from the lands map against the underlay, seeded flood fills over land, the majority polity per tile, a review report; a hand-written polity catalog for `scratch`

## DD-019: Level-Aware Polity Merge and Per-Import Settings — done

`saskan-import-polities --settings NAME`: one settings file and report per border map
A polity re-import refines broader records of other sources (a region within its land) instead of conflicting; conflicts show `held → imported`
The regions of Saskantinon and Komikol imported into `scratch` from the regions map; Komikols Islands named as on the map

## Later


Provinces from their own clean Inkarnate layer, with the DD-019 per-map import
Polity import helpers: label boxes from labelled / clean export pairs (cut-outs for the AI agent to read, seed suggestions), memberships suggested from overlap, nearest-area fill for offshore islands, a preview with area names and enough colours
Map labels from data: label text tags and anchor points (importers may help collect them), placement by zoom with collision, drawn in Ursina
Map icons from data: own symbols or generated marks, never Inkarnate's

Elevation as tile height, once elevation is filled from control points

Elevation control points with inverse-distance fill (ADR-007)
Population rules, settlement patterns and population groups, land and marine (ADR-008)
Migration routes (ADR-008)
River and road networks, drawn as smoothed seeded curves (ADR-005 §4)
Multi-scale levels beyond DD-014: patch storage, seeded generation, L2–L3, lines rebuilt per level (ADR-006)
Dataset editor (editing values, selecting several tiles), and the data ↔ Inkarnate workflow
Map tools as plug-ins: one small interface (keys, press, drag, release, refresh) so a new tool does not touch the view controller, the action list and `main.py`; to be designed when the third tool (probably the dataset editor) arrives
Catalogs listed in one table (name → loader and schema), so a new catalog such as settlements is cheaper to add
Coastlines drawn as lines, derived from `surface`; lakes versus seas, wetlands, depth
Elevation hints and terrain types from the map image (ADR-007)
Structured import from Inkarnate's Universal VTT export (`.dd2vtt`): wall geometry from qualifying lines and shapes, as a source alongside raster reading (ADR-007); first inspect real exports to see which lines and shapes come through. Only the author's own geography is taken, never Inkarnate's art
Settlement catalog with populations (ADR-005, ADR-008); linking districts to settlements
Polity defaults and rules; marine provinces (ADR-008 §5)
Perspectives: `viewpoint` overlays from the lore-graph prototype (ADR-008 §9)
Other languages: tag translation tables (ADR-005 §5); a tool listing glossary tags with no text
Display extras: per-land border colours, claimant colours on hatching, smoothed borders, a border legend, a trace overlay of an import image while editing, a minimap, saved views, smooth camera moves, refit on window resize
Grid level follow-ups: descending with camera zoom, moving between patches, checking that level sizes divide by whole numbers (DD-003)
DTOs and a client-server boundary, when persistence or a network needs them (ADR-002, ADR-004)
