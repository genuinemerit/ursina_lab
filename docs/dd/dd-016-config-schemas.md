# DD-016: Config Schemas

**Status:** Done — 22-Dec-2026
**Type:** Refactor - Infrastructure (config loading), Data (schema reading)
**Branch:** `develop`
**Design:** ADR-004 (JSON Schema for file shape), DD-004 (data files checked by schema, then by meaning), DD-013 (`#:schema` lines, Even Better TOML), housekeeping audit of 22-Dec-2026

---

## Overview

The map data files are checked in two steps: a **JSON Schema** checks their shape (tables, keys, types, ranges), and code checks their meaning (ids exist, days fit). The four **configuration files** in `infrastructure/config/` do not work this way: every check is written by hand.

| File | Loader | What it sets |
| --- | --- | --- |
| `display.toml` (181 lines) | `display_config.py` (356 lines) | Starting view, keys, colours, camera, levels, measure, collect, layer styles |
| `app.toml` (28) | `app_config.py` (128) | Map data folder, dataset, asset folder, language, clipboard command |
| `grid.toml` (31) | `grid_config.py` (83) | Grid levels: hex size and extent |
| `import_land_water.toml` (31) | `import_config.py` (112) | Land/water importer settings |

Shared helpers in `toml_config.py` (94 lines) pass the file name and table name through every call so that errors can name them. This has three costs:

- **Unknown keys are ignored.** A misspelt optional setting (`show_fsp = false`) is silently skipped, and the default is used. The data schemas reject unknown keys.
- **No help while editing.** VS Code checks and completes data files as you type (DD-013), but not config files.
- **Each new setting costs code.** About five lines of loader per setting, plus tests for each "must be positive" rule.

This DD gives each config file a schema, checked by the same code that checks data files. The loaders keep only the checks a schema cannot make, and become plain readers.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **One schema per config file**: `display.schema.json`, `app.schema.json`, `grid.schema.json`, `import_land_water.schema.json`, in a new package `infrastructure/config/schemas/` | Config schemas sit next to the config they describe; data schemas stay in `data/schemas/`. |
| D2 | **One reader**: `read_toml(path, kind)` in `data/repositories/toml_files.py` gains a `package` argument (default: the data schemas). `toml_config.read_config` calls it with the config schema package, for both the packaged file and a file given by path | Data and config files are read, parsed and checked the same way, with the same error format. |
| D3 | **What the schemas check**: required and optional tables and keys; types; number ranges (`exclusiveMinimum: 0` for "positive", `maximum: 1` for opacities, `exclusiveMinimum: 1` for `zoom_step`, `exclusiveMaximum: 90` for `max_tilt_deg`); colours by pattern (`#rrggbb` or `#rrggbbaa`); `dash_km` and `gap_km` together (`dependentRequired`); the clipboard command as a list of non-empty strings; **unknown keys rejected** (`additionalProperties: false`) | Everything about shape moves out of code. Rejecting unknown keys catches misspellings, as for data files. |
| D4 | **What stays in code**: checks that need other files or several values at once: layer styles against the registry (layer exists; enum values and ids), the starting layer against the dataset, each key bound once (`KeySettings`), grid extents (`Extent` checks min < max), paths resolved from `apps/saskan_grid/`, language and dataset as plain names | A schema sees one file; these rules need the registry, the dataset or the file system. |
| D5 | **Defaults stay in code.** Optional settings (`[window] show_fps`, `[clipboard] command`, `[ursina]`, `[i18n]`) keep their defaults in the dataclasses; a schema's `default` is documentation only | jsonschema does not fill in defaults, and one place for each default is enough. |
| D6 | **Error messages**: shape errors read like data-file errors, e.g. `display.toml (packaged): $.measure.line.thickness: 0 is less than or equal to the minimum of 0`. Meaning errors keep their present wording | Some messages become less friendly than the hand-written "must be positive", but there is one format to learn, already described in the data guide (§6.5). Open question 1. |
| D7 | **`#:schema` lines** at the top of each config file, pointing at its schema, so Even Better TOML checks and completes them | Same help as for data files. |
| D8 | **Loaders become plain readers**: after the schema check, a loader builds its dataclasses with direct reads (`table["thickness"]`). `number`, `whole`, `text`, `required_table` and the `source`/`table_name` arguments go | Expected sizes: `display_config.py` about 150 lines (from 356), `toml_config.py` about 30 (from 94), `import_config.py` and `app_config.py` about half. No behaviour changes for valid files. |
| D9 | **Tests**: every schema is valid JSON Schema and accepts its packaged file (as `test_schema_files.py` does for data); a misspelt key is rejected for each file; error tests that matched hand-written messages are changed to match the schema path (`$.measure.line.thickness`). Meaning tests are unchanged | The shape rules are now data, so one test per kind of rule is enough, not one per setting. |

## Modules

| Module | Change |
| --- | --- |
| `infrastructure/config/schemas/` (new) | Four schemas and an `__init__.py` |
| `data/repositories/toml_files.py` | `read_toml(path, kind, package=...)` |
| `infrastructure/config/toml_config.py` | `read_config` reads through `read_toml`; field helpers removed |
| `display_config.py`, `app_config.py`, `grid_config.py`, `import_config.py` | Shape checks removed; meaning checks kept |
| The four `.toml` files | `#:schema` line |
| Tests | Schema tests; error tests updated |
| Docs | Data guide §2 (config files are checked as you type) and §6.5 (messages); CLAUDE.md; this DD → Done |

## Tasks

- [x] `read_toml` takes a schema package; data-file tests unchanged.
- [x] `grid.schema.json` and `grid_config.py` first (smallest), to settle the pattern.
- [x] `app.schema.json`, `import_land_water.schema.json` and their loaders.
- [x] `display.schema.json` and `display_config.py`.
- [x] `#:schema` lines. *Still to do by hand:* check in VS Code that a misspelt key is underlined (no taplo command-line tool here).
- [x] Tests: schemas valid, packaged files accepted, unknown keys rejected, error tests updated.
- [x] black, isort, mypy (strict), pylint 10.00; 100% coverage of the loaders.
- [x] Run the app, the importer (`--dry-run`) and `saskan-check-data`: unchanged.
- [x] Docs.

## Out of scope

- A table of catalogs, so new catalogs are cheaper to add (on the Later list)
- Map tools as plug-ins (on the Later list)
- User-level config (a personal `display.toml` over the packaged one)
- Moving any setting between files, or renaming settings

## Open questions

Settled on 22-Dec-2026, all as recommended: the schema's own wording for shape errors; unknown keys are errors; schemas next to the config files.

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- The packaged config files load exactly as before (same settings objects).
- A misspelt key in any config file stops the app with the file and the key named; VS Code underlines it.
- The config loaders together are at least 40% shorter.

## Outcome

- 664 tests pass (651 before the new schema tests). The new `test_config_schemas.py` checks that each schema is valid and has no `$id`, that it accepts its packaged file, that the file's first line points at it, and that it rejects an unknown table. It also checks that `[keys]` lists exactly the `Action` values. Error tests now match the schema path, e.g. `$.camera.pan_speed: 0 is less than or equal to the minimum of 0`. The config loaders, `toml_config.py` and `toml_files.py` are at 100% coverage. black, isort, mypy (strict), pylint (10.00) and the doctests are clean.
- **Same settings**: the four packaged files load to identical settings objects, checked against the previous commit's loaders. The app, `saskan-check-data` and `saskan-import-land-water --dry-run` run as before.
- **Size**: the config loaders went from 773 to 477 lines (−38%; `display_config.py` 356 → 200). This is just short of the 40% in the acceptance criteria. What remains is the registry and dataset checks and building the settings objects, which a schema cannot replace.

Changes from the plan:

- **D2**: `toml_files.py` gained `check_toml(text, label, kind, package)`, which parses and checks text; `read_toml` reads a file and calls it. `read_config` calls `check_toml` too, so the packaged files are read through `importlib.resources` as before.
- **D3 and D4, plain names**: dataset and language names are checked by a schema pattern (no slashes), not in code.
- **D4, odd sizes**: the importer's odd filter sizes stay in code. A schema can say "odd" only as `not: {multipleOf: 2}`, whose message is unreadable.
- **D6, colour messages**: a pattern rule may carry an `errorMessage`, which replaces jsonschema's wording. Colours read `'grey' is not a colour: use "#rrggbb" or "#rrggbbaa"` instead of showing the regular expression. Editors ignore the extra keyword.
- **Whole numbers**: jsonschema counts `7.0` as an integer, so the loaders convert whole-number fields with `int()`. `fill_px = 7.0` is read as 7, where it was refused before.
- **Data guide**: §2 says the config files are checked as you type; §6.5 gains two config messages (an unknown setting, a bad colour).
