# DD-013: Dataset Authoring Guide & Tools

**Status:** Done — 20-Dec-2026
**Type:** Documentation + Tooling (user guide, data check command, editor settings)
**Branch:** `develop`
**Design:** ADR-005 (map data model), ADR-006 (world frame, levels), ADR-007 (imports), ADR-008 (polities); DD-004, DD-005, DD-010, DD-012

---

## Overview

An "Idiot's Guide to Saskan Grid Data": a plain-language guide for someone who knows the Saskan lore and basic tools (VS Code, a terminal, git) and wants to create or change map data by hand. Its main reader is the project owner. It is not a technical manual: it explains what the files are, how they are meant to work, and how to make, check and review a change.

Light tooling comes with it:

- a **check command** that loads datasets without starting the 3D app and reports problems in plain words;
- **editor checking**: Even Better TOML checks data files against the schemas as you type.

Clicking to collect tile lists belongs to DD-015 (map tools). An editor with its own interface, and any move to SQLite or Postgres, stay on the "Later" list. The guide says that only the data layer's repositories read files, so a later storage change does not change how the data is meant to work.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **One guide**, `docs/user/data-guide.md`, linked from `docs/README.md`, the root `README.md` and a short `map_data/README.md` pointer | `docs/user/` is the planned home for user docs; a pointer in `map_data/` meets the reader where they edit. One file is easy to search. |
| D2 | **Audience**: the project owner first; written so any lore-literate collaborator could follow. Explains TOML only as far as the data files use it; links out for the rest | Matches who will do the work now, without shutting others out. |
| D3 | **Every item is labelled** as *settings* (rarely changes, shapes how data is read: registry, UI glossary text, dataset level and extent, image alignment), *lore data* (the Saskan content: catalogs, layer records, sources, place names) or *generated* (rebuilt by a command, never hand-edited: `imports/`, imported layer records) | The reader's first question about any file is "is this mine to change?" |
| D4 | **Planned layers and catalogs** are listed in their own clearly marked table (population layers, settlement pattern, composition, rivers on edges, roads, settlements catalog, marine counterparts), with what they will hold. Nothing in it can be entered yet | Shows where the data model is heading, so hand data can be gathered in a compatible shape now. |
| D5 | **Extending the data model** has its own section, split by what each change needs (see below) | Most extensions are data-only; the guide should make the cheap ones obvious and the expensive ones visible before work starts. |
| D6 | **Check command**: `poetry run saskan-check-data [--dataset NAME]`. With no option it checks **every dataset folder** under `map_data/`. For each it prints `OK` with a summary (tiles, layers with record and tile counts, catalog sizes, sources) or the problem. Exit code 0 if all pass, 1 otherwise | Checks a change in seconds, without the 3D window; a summary also shows that the change landed (e.g. "landform: 4 records, 312 tiles"). |
| D7 | **One error per dataset**: the loader stops at the first problem, and the check reports that one. The message names the file and, where known, the record and field | Collecting every error would need the loader rewritten for little gain while editing one file at a time. Fix, re-run. |
| D8 | **Missing glossary tags are warnings**: the check lists every tag the data uses (layer names, enum values, catalog names and titles, source names) that the configured language's glossary lacks. Warnings never fail the check | A missing tag shows as itself in the app and is easy to miss; translation must never block data (ADR-005 amendment). Folds in the "missing-tags tool" from the roadmap's Later list. |
| D9 | **Pure core**: `infrastructure/data_check.py` builds the report (summary, warnings, text) from loaded objects and tested; `infrastructure/run_check_data.py` holds `main` and the script entry | Same split as the land/water importer. |
| D10 | **Editor checking** (revised in implementation): the schemas drop their relative `"$id"`, which made Taplo (Even Better TOML) reject every schema, so nothing was checked in the editor. Without it, each file's `#:schema` line works and errors show inline with line numbers. No `.taplo.toml`: Taplo's formatter cannot keep several tiles per line, so the guide says not to format data files instead | Planned as a `.taplo.toml` to stop the formatter reflowing tile lists; testing showed no setting keeps eight per line, and showed the schemas were not being applied at all. |
| D11 | **Help from scripts and AI** is a section of advice, not tooling: drafting records from lore notes, making tile lists from shapes with the existing domain functions (`in_range`, `hexes_in_extent`, `world_to_hex`), writing a new importer by following the land/water one. Rule: anything generated is checked with the command and looked at in the app before it is committed, and records carry a source that says where they came from | These are useful now and need nothing new; the source rule keeps machine-made data traceable and replaceable on re-import. |
| D12 | **Lore boundary**: the guide repeats the scope rule — this map holds where things are and when; relations between peoples, history and roads-as-networks belong to the lore-graph and network prototypes. New catalogs are proposed as a DD so the overlap is checked first | Avoids building here what another prototype owns. |

## Guide outline

1. **The map in one page** — tiles, levels, layers, catalogs, sources, days; how they fit. No code.
2. **What lives where** — an inventory of `map_data/`, each item with a sentence and its D3 label:
   `registry.toml`, `glossary/<language>.toml`, `references/`, and per dataset `dataset.toml`, `sources.toml`, `polities.toml`, `districts.toml`, `layers/<layer>.toml`, `imports/`. Also where settings outside `map_data/` live (`app.toml` picks the dataset and language; `display.toml` colours; `grid.toml` levels; `import_land_water.toml`).
3. **How each part is meant to work**
   - Registry vs. glossary vs. `dataset.toml`: what exists, what it is called, which area this dataset covers.
   - Glossary and languages: tags, sections, `{field}` placeholders; adding Spanish (`es.toml`, switch `[i18n] language`); what a missing tag looks like.
   - Sources: why every record has one; source dates and notes.
   - References and imports: image alignment (scale, origin pixel); what an import writes and what it leaves alone on re-import; ideas for later importers from Inkarnate (single-layer exports such as water, mountains or forest; filtered or simplified copies; a hand-painted mask).
   - Time: day numbers, `valid_from` / `valid_to`, and how a change of owner is written as two records.
   - Layers: a table of every current layer (meaning, kind, unit or values, aggregation) and the planned table (D4).
4. **Inside a dataset** — top-level settings of each file, then each record type field by field: layer records (`tiles`, `value`, `source`, validity), polities (levels, `boundary`, `title`, `names` over time, memberships), districts, sources, `none` vs. no record.
5. **Finding tiles** — `(q, r)` in the inspector title; how q and r run on the map (columns and slants); reading tiles off the underlay at reduced tile opacity (`u`); shortcuts from patterns and short Python snippets; tile collecting coming in DD-015.
6. **Making a change** — edit in VS Code (schema hints) → `saskan-check-data` → run the app on the dataset (`--dataset`) and look → `git diff` → commit. A table of common error messages, what they mean and what to fix.
7. **Extending the data model** (D5):
   - *A new value for an enum layer* (e.g. landform `marsh`): add it to `values` in `registry.toml` and a glossary entry; optionally a colour in `display.toml`. No code.
   - *A new layer of an existing kind* (`num`, `enum`, `ref`, `refs`): a `[layers.<name>]` table in the registry (category, kind, unit or values or catalog, range, aggregation), a `layer.<name>` glossary entry, then `layers/<name>.toml` in a dataset. No code; it shows up in the app's layer list.
   - *A new unit or category*: a small schema and code change; ask for it.
   - *A new catalog, polity level, record shape, or data on edges and corners* (settlements, rivers): needs a DD.
   - Before any of these: is it map data or lore relations (D12)?
8. **Help from scripts and AI** (D11).
9. **Quick reference** — commands, file paths, a blank example of each file type.

## Modules and files

| Item | Contents |
| --- | --- |
| `docs/user/data-guide.md` | The guide |
| `apps/saskan_grid/map_data/README.md` | A few lines: what this folder is; read the guide |
| `infrastructure/data_check.py` (pure) | `DatasetReport` (summary counts, warnings), `missing_tags(dataset, registry, glossary)`, `report_text` |
| `infrastructure/run_check_data.py` | `main(argv)`: find dataset folders, load each, print reports, exit code |
| `pyproject.toml` | Script `saskan-check-data` |
| `data/schemas/*.schema.json` | `"$id"` removed (D10) |
| `domain/models/time.py`, `layer.py` | Clearer error text: days as written in files, tiles as `[q, r]` |

## Tasks

- [x] `data_check.py` with tests: summary counts on the test bed; missing tags found and listed once; no warnings when all tags exist.
- [x] `run_check_data.py` with tests: all datasets OK; one broken dataset (temporary copy) reports its error and exits 1; `--dataset` checks one; unknown dataset name is an error.
- [x] Editor checking: schemas load in Taplo; every data file lints clean (D10).
- [x] Write the guide; every command and example in it tried against the real files.
- [x] `map_data/README.md`; links from `docs/README.md` and the root `README.md`.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of `data_check.py`.
- [x] Docs: roadmap, CLAUDE.md (command list), this document → Done with an outcome section.

## Out of scope

- A dataset editor with its own interface; storage in SQLite or Postgres (Later list)
- Collecting tiles by clicking (DD-015)
- Reporting every error in one run (D7)
- New layers, catalogs or values — the guide explains how; adding them is separate work
- Translating the glossary

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- `poetry run saskan-check-data` reports both datasets OK with summaries, and lists any missing tags as warnings.
- Following the guide alone, a new enum value and a new layer can be added and seen in the app (tried once, then reverted).

## Outcome

- 596 tests pass (582 before): 13 for the check command and report, 1 guarding the schemas against `"$id"`; the interval-text tests were updated. `data_check.py` and `run_check_data.py` are at 100% coverage. black, mypy (strict) and pylint (10.00) are clean; doctests pass.
- **`saskan-check-data`** (also `tools/dev/check_data`, runnable from any folder) checks both current datasets in about 0.5 s. Neither has missing glossary tags.
- **Editor checking now works.** Taplo 0.9 (the engine of Even Better TOML) rejected all seven schemas because of their relative `"$id"`, so VS Code had been checking nothing. With it removed, every data file lints clean, and a broken copy shows errors such as `"regoin" is not one of ["land","region","province"]` at the right line. A test keeps `"$id"` out.
- **No `.taplo.toml`** (D10 revised): Taplo's formatter always puts one array item per line once an array spans lines, and realigns comments; no setting prevents it. The guide asks for "Format Document" not to be used on data files (format-on-save is off by default).
- **Clearer messages.** Writing the guide's error table from real messages showed two unreadable ones: overlapping records printed `tile HexCoord(-4, -3, 7) [, ) overlaps record 1 [, )`, and duplicates printed `HexCoord(...)`. Tiles now show as `[q, r]` as in the files, and days as written, e.g. `(valid_from 1000)` or `(always)`; this also applies to name, membership and catalog validity messages.
- **The guide** (`docs/user/data-guide.md`) follows the outline; its error table and examples were produced from the real files and commands. `map_data/README.md` points to it.

Notes:

- The check stops at the first error per dataset (D7). Schema errors count from 0 (`$.polities[3]`) while record numbers count from 1; the guide says so. Making them agree would mean rewriting jsonschema's paths; not worth it now.
- **Guide tried:** on a temporary copy of the map data, the guide's steps for a new landform value (`marsh`) and a new layer (`biome`) loaded first time; the check listed the one value deliberately left without glossary text, and `biome` joined the layer cycle. Nothing was kept.

