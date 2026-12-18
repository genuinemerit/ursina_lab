# DD-004: Property Registry, Layers & Time

**Status:** Done — 18-Dec-2026
**Type:** Feature - Domain, Data, Infrastructure (config)
**Branch:** `develop`
**Design:** ADR-004 amendment, ADR-005 §1–2 and §5–7, ADR-007 §3

---

## Overview

Load a hand-written map dataset from TOML, check it, and answer "what does this layer show on day N?":

- declare layers in a TOML **property registry**, checked by JSON Schema;
- add domain models for i18n tags, time validity, layer definitions, layer records and sources;
- load a **dataset** (extent, sources, one file per layer) with shape checks (JSON Schema) and meaning checks;
- build a 12 × 12 **test bed** with geographic layers;
- configure where map data lives in `app.toml`.

Political data (polities, memberships, `province`, `claims`) is DD-005. Nothing is rendered (DD-006).

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | Network segments (rivers, roads) and polity defaults and rules (ADR-008 §5) are left out | Nothing uses them yet. They come with rivers and roads and with population rules. |
| D2 | Value kinds **`num` and `enum`** only; `ref` and `refs` come in DD-005 with the polity catalog, and `dist` with population groups | Each kind arrives with the first catalog and layer that need it, so every kind is tested against real data. |
| D3 | Map data lives in **`apps/saskan_grid/map_data/`**, apart from the `src/.../data/` code package | It is project content, not code. `app.toml` names the folder and the active dataset; relative paths resolve from `apps/saskan_grid/`. |
| D4 | The **domain validates its own models**: values against their layer definition, overlapping records, tag format. The loader adds JSON Schema shape checks, cross-file checks and the file and record in every message | Same pattern as `HexCoord` and `GridSpec`; models are never invalid, whoever builds them. |
| D5 | **Provenance**: a layer file's `source` applies to all its records; a record may override it. Every source must be in the dataset's sources catalog | ADR-007 §3 requires a source on every value, and hand entry stays concise. |
| D6 | Tiles are written as **`[q, r]` pairs**; `s` is derived. One record can list many tiles | Short to type and impossible to get the invariant wrong. |
| D7 | A tile outside the dataset's extent is an **error** | It is almost always a typo. |
| D8 | Source dates are **ISO strings** (`"2026-12-18"`), not TOML dates | JSON Schema has no date type; a string with a pattern checks the same way in the loader and in VS Code. |
| D9 | Free-text **`notes`** are allowed on datasets and sources | They are author notes, never displayed, so the i18n rule (ADR-005 §5) does not apply. |

## Data files

```text
apps/saskan_grid/map_data/
├── registry.toml            # layer definitions, shared by all datasets
└── testbed/
    ├── dataset.toml         # grid level, extent, notes
    ├── sources.toml         # source catalog
    └── layers/
        ├── surface.toml     # one file per layer, named after it
        ├── landform.toml
        ├── water_fraction.toml
        └── elevation_m.toml
```

Each file starts with a `#:schema` comment pointing at its schema in `src/saskan_grid/data/schemas/`, so VS Code (Even Better TOML) checks it as you type.

### Registry

```toml
#:schema ../src/saskan_grid/data/schemas/registry.schema.json

[layers.elevation_m]
category = "geographic"
kind = "num"
unit = "m"
range = [-500, 9000]
aggregate = "mean"

[layers.water_fraction]
category = "geographic"
kind = "num"
unit = "fraction"
range = [0, 1]
aggregate = "mean"

[layers.surface]
category = "geographic"
kind = "enum"
values = ["land", "water", "mixed"]
aggregate = "mode"

[layers.landform]
category = "geographic"
kind = "enum"
values = ["plains", "hills", "mountains", "plateau", "valley", "basin", "desert"]
aggregate = "mode"
```

Rules, enforced by the schema:

| Field | Allowed |
| --- | --- |
| `category` | `geographic`, `political`, `people`, `transport` (ADR-005) |
| `kind` | `num`, `enum` (D2) |
| `unit` (`num` only, required) | `m`, `km`, `km2`, `people`, `people_per_km2`, `km_per_day`, `fraction` |
| `range` (`num` only, optional) | `[min, max]` with min ≤ max |
| `values` (`enum` only, required) | unique tag segments; each doubles as a tag suffix, e.g. `landform.hills` |
| `aggregate` | `num`: `sum` or `mean`; `enum`: `mode` (ADR-005 §2) |

### Dataset and sources

```toml
#:schema ../../src/saskan_grid/data/schemas/dataset.schema.json
level = "L0"
notes = "12 x 12 test bed near the world origin. Not canon."

[extent]                     # 12 columns x 12 hexes = 144 hexes
min_x_km = -210.0
min_y_km = -240.0
max_x_km = 175.0
max_y_km = 220.0
```

```toml
#:schema ../../src/saskan_grid/data/schemas/sources.schema.json
[[sources]]
id = "source.testbed"
name = "source.testbed.name"
date = "2026-12-18"
notes = "Hand-entered test data."
```

### Layer files

```toml
#:schema ../../../src/saskan_grid/data/schemas/layer.schema.json
layer = "landform"
grid = "L0"
source = "source.testbed"

[[records]]
tiles = [[0, 0], [1, -1], [1, 0]]
value = "hills"

[[records]]                  # a marsh drained on day 500
tiles = [[-2, 1]]
value = "basin"
valid_to = 500

[[records]]
tiles = [[-2, 1]]
value = "plains"
valid_from = 500
source = "source.testbed"    # optional per-record override
```

`valid_from` (inclusive) and `valid_to` (exclusive) are whole days; a missing bound means unbounded (ADR-005 §6).

## Checks

Shape checks come from the four JSON Schemas. Meaning checks:

| Check | Where |
| --- | --- |
| Tag format: lowercase ASCII segments joined by dots, at least two segments | domain (`Tag`) |
| `valid_from < valid_to` when both are given | domain (`Validity`) |
| `num` value is a number within `range`; `enum` value is in `values` | domain (`LayerDef.check_value`) |
| No two records for the same tile in one layer overlap in time | domain (`Layer`) |
| No tile is listed twice in one record | domain (`LayerRecord`) |
| A layer file's `layer` is in the registry; each layer has one file, named after it | loader |
| A layer file's `grid` is the dataset's `level`; the level exists in `grid.toml` | loader |
| Every tile lies inside the dataset extent | loader |
| Every `source` is in the sources catalog; source ids are unique | loader |

Every error is a `ValueError` naming the file and, for records, the record number and tile.

## Domain models

| Module | Contents |
| --- | --- |
| `domain/models/tag.py` | `Tag` (a `NewType` of `str`), `tag(text) -> Tag` (validates), `is_tag_segment(text)` |
| `domain/models/time.py` | `Day = int`; `Validity(valid_from: Day \| None, valid_to: Day \| None)` with `contains(day)` and `overlaps(other)`; `ALWAYS` |
| `domain/models/registry.py` | `ValueKind` (`NUM`, `ENUM`), `Category`, `Unit`, `Aggregate` (StrEnums); `LayerDef(name, category, kind, unit, range, values, aggregate)` with `check_value(value)`; `Registry(layers: Mapping[str, LayerDef])` |
| `domain/models/layer.py` | `LayerValue = float \| str`; `LayerRecord(tiles: frozenset[HexCoord], value, validity, source)`; `Layer(definition, grid, records)` |
| `domain/models/catalog.py` | `Source(id, name: Tag, date: datetime.date, notes)` |
| `domain/models/dataset.py` | `Dataset(level, extent, sources: Mapping[str, Source], layers: Mapping[str, Layer])` |

`domain/services/timeline.py`: `layer_on_day(layer, day) -> dict[HexCoord, LayerValue]` returns each tile's value that day; tiles with no record that day are absent.

## Tasks

### 1. Domain

- [x] Models above, frozen dataclasses with validation in `__post_init__`; mappings exposed read-only.
- [x] `timeline.layer_on_day`.
- [x] Exports in `domain/models/__init__.py` and `domain/services/__init__.py`.

### 2. Schemas

- [x] `data/schemas/registry.schema.json`, `dataset.schema.json`, `sources.schema.json`, `layer.schema.json` (JSON Schema 2020-12), shipped as package data.
- [x] `additionalProperties: false` throughout, so misspelt keys are caught.

### 3. Loader (`data/repositories/map_repository.py`)

- [x] `load_registry(path) -> Registry`.
- [x] `load_dataset(path, registry, grid_level) -> Dataset`. It reads `dataset.toml`, `sources.toml` and `layers/*.toml`.
- [x] Shared helper: read TOML, validate against a named schema, raise `ValueError` with file and JSON path.

### 4. Config

- [x] `infrastructure/config/app.toml`:

  ```toml
  [map_data]
  root = "map_data"      # relative to apps/saskan_grid/
  dataset = "testbed"
  ```

- [x] `load_app_config(path=None) -> AppConfig(map_data_root: Path, dataset: str)`, same style as `load_grid_level`.
- [x] `load_configured_dataset() -> Dataset` in `infrastructure/`: wires `app.toml`, `grid.toml`, the registry and the dataset together, ready for the app in DD-006.

### 5. Test bed

- [x] `map_data/registry.toml` with the four layers above.
- [x] `map_data/testbed/` with 144 hexes:
  - `surface` on every tile: mostly land, a small lake, a stretch of coast with `mixed`;
  - `water_fraction` on water and mixed tiles;
  - `landform` on every land tile, with one change over time (the drained marsh);
  - `elevation_m` on about a dozen tiles (sparse; control points and fill come later).

### 6. Tests

- [x] Domain: tags, validity (bounds, `contains`, `overlaps`), `LayerDef.check_value` for both kinds, overlap and duplicate-tile errors, `layer_on_day` before, at and after a change.
- [x] Schemas: a valid and an invalid example for each file type, including misspelt keys.
- [x] Loader: one test per meaning check in the table, each with a small broken fixture in `tmp_path`; errors name the file and record.
- [x] Config: `app.toml` defaults, custom path, absolute and relative roots, errors.
- [x] Test bed: loads cleanly through `load_configured_dataset()`; `surface` covers all 144 tiles; the drained marsh reads `basin` on day 499 and `plains` on day 500.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of new modules.

### 7. Docs

- [x] CLAUDE.md: status (DD-004 done, DD-005 next); where map data lives.
- [x] READMEs and roadmap: mark DD-004 done.
- [x] This document: status → Done, outcome section.

## Out of scope

- Polities, memberships, `province`, `claims`, `ref` / `refs` kinds, names over time, `viewpoint` (DD-005)
- `dist` kind and people layers (with population rules)
- Polity defaults and rules (ADR-008 §5); network segments (ADR-005 §4)
- Requiring a dense layer to cover every tile; aggregation across levels (single level only)
- Translation tables for tags (ADR-005 §5)
- DTOs (ADR-004 amendment); rendering (DD-006)

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- The test bed loads through `app.toml` with no code changes, and editing a TOML file to break any rule in the Checks table produces a clear error naming the file.
- `layer_on_day` gives the expected values for the test bed before and after its change.

## Outcome

- 220 tests pass (125 before, 95 new); 100% coverage of every module except the Ursina entry point. black, mypy (strict) and pylint (10.00) clean.
- The test bed loads through `app.toml`: 144 hexes (117 land, 12 coast, 15 water: sea along q = 5 and a three-hex lake), with 4 layers. The drained marsh at `[-2, 1]` reads `basin` on day 499 and `plains` on day 500.
- The test-bed layer files were generated once by a throwaway script, so every tile was placed deliberately. From now on they are hand-edited data; the script was not kept.

Changes from the draft, all small:

- `LayerRecord(tiles, value, source, validity)`: tiles are a tuple rather than a frozenset, so a tile listed twice can be detected; `validity` comes last because it defaults to "always".
- `LayerDef.range` is named `value_range` in code, to avoid shadowing the built-in `range`.
- `Dataset` holds the level's `GridSpec` (not just its name) and the dataset `notes`.
- `load_dataset(folder, registry, spec_for_level)` takes a function that returns the `GridSpec` for a level, so the data layer does not depend on infrastructure config. `load_configured_dataset(app_config=None, grid_config=None)` lives in `infrastructure/map_data.py` and supplies it from `grid.toml`.
- A layer file's top-level `source` is optional; a record with no source from either place is an error.
- Add-on: `tools/run/run_saskan_grid` starts the app from any folder, running `poetry install` first if the environment is missing.
- Shared helpers: `data/repositories/toml_files.py` (read TOML and check it against a schema) and `infrastructure/config/toml_config.py` (read packaged or custom config; `grid_config.py` now uses it too).

