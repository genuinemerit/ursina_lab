# DD-012: Land/Water Import

**Status:** Done — 20-Dec-2026
**Type:** Feature - Infrastructure (importer, config), Data
**Branch:** `develop`
**Design:** ADR-007 (one importer per source type, project data as master copy, provenance, import report, the Inkarnate land/water method), ADR-005 (layers, real units), DD-010 (alignment), DD-011 (scratch dataset)

---

## Overview

The first importer (ADR-007 §1): read the Inkarnate map, decide which pixels are water, and write `water_fraction` and `surface` for every L0 tile of the scratch dataset.

- **Mask**: a pixel is water when its colour is the map's blue-grey; thin features (rivers, border lines) are removed by a size filter, and text over water is filled back in;
- **Per tile**: `water_fraction` = the share of water pixels inside the hex; `surface` follows from it (land, water or mixed);
- **Output**: readable layer files in `map_data/scratch/layers/`, every record with source `source.saskan_map`, plus an **import report** and a **mask preview image** for review;
- **Run on purpose**: a Poetry script, `saskan-import-land-water`, with a dry-run option; it never overwrites values from another source.

Measured colours (sampled across the map): water is blue-grey, hue 185–200°, saturation about 70–80 (of 255), value about 75–110; land is tan, brown or olive, hue 30–50°, saturation about 100–110, value 135–165. The two separate cleanly by hue.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **Water by colour**: a pixel is water when its hue is in `[160°, 240°]` and its saturation and value fall within configured bounds | The sampled colours separate by hue alone with a wide margin; the other bounds guard against grey text and dark ink. |
| D2 | **Clean the mask** with Pillow filters: a *closing* (fill gaps up to `fill_px`, default 7) so labels over the sea stay water, then an *opening* (drop features thinner than `min_width_px`, default 9) so rivers and coloured border lines do not count as water | ADR-007 calls for a size filter. Both are fast built-in filters (`MaxFilter` / `MinFilter`); lakes and seas are far wider than 9 px. |
| D3 | **Per tile**: the hex is drawn as a polygon in pixel space (corners through `world_to_pixel`), and `water_fraction` is the mean of the mask inside it, over the part of the hex that lies on the image. A tile entirely off the image gets no record | Exact hex shapes, about 3,000 pixels per hex; edge tiles are not diluted by off-image space. |
| D4 | `water_fraction` is **rounded** to `fraction_step` (default 0.05) | Real precision is far coarser than 0.01, and rounding lets tiles with the same value share a record, keeping files short and readable. |
| D5 | **`surface`** from the fraction: `land` below `land_below` (0.1), `water` at or above `water_from` (0.9), otherwise `mixed` | The `surface` enum's three values; thresholds configurable. Lakes and seas are both water; telling them apart is later work. |
| D6 | **Layer files are written by the importer**, grouped by value, tiles sorted and wrapped a few per line, with a header comment naming the import and its settings; valid against `layer.schema.json` and reloaded through the normal loader before anything is replaced | Files stay readable for review and hand editing (the authoring workflow); the loader check guarantees the app can read them. No new TOML-writing dependency is needed. |
| D7 | **Provenance and re-imports (ADR-007 §2–3)**: records carry `source = "source.saskan_map"`. On re-import, the importer replaces only records from that source; a tile that has a record from **another** source (a hand edit) keeps it and is listed in the report as a conflict | Project data is the master copy; a re-import never silently undoes editing. |
| D8 | **Report and preview**: `map_data/scratch/imports/land_water.md` (settings, counts of land / water / mixed tiles, conflicts, tiles off the image) and `land_water_mask.png` (the cleaned mask over a faded copy of the map, about 1,000 px wide) | Review is part of the workflow (ADR-007 "bitmap extraction remains approximate"). Small enough to commit beside the data. |
| D9 | **Settings** in `infrastructure/config/import_land_water.toml`: colour bounds, `fill_px`, `min_width_px`, `fraction_step`, `land_below`, `water_from`, preview width and palette size | Everything likely to be tuned is configurable. |
| D10 | **Command**: `poetry run saskan-import-land-water [--dataset scratch] [--dry-run]`; the dataset must name an underlay with an image (DD-010). `--dry-run` writes only the report and preview | One explicit act per import; a dry run lets settings be tuned before data changes. |
| D11 | Pillow becomes a **direct dependency** (today it comes in through Ursina) | The importer uses it on purpose; it should not depend on Ursina's choices. |

## Modules

| Module | Contents |
| --- | --- |
| `infrastructure/importers/land_water.py` | `water_mask(image, settings)`, `tile_fractions(mask, alignment, spec, tiles)`, `surface_for(fraction, settings)`, `merge(existing, imported, source)` → records and conflicts |
| `infrastructure/importers/layer_writer.py` | Readable layer TOML from records (grouped, sorted, wrapped) |
| `infrastructure/importers/report.py` | The Markdown report and the preview image |
| `infrastructure/importers/run_land_water.py` | The command: load config and dataset, run, check by reloading, write |
| `infrastructure/config/import_land_water.toml` + loader | Settings (D9) |

The importer works on Pillow images and domain models; nothing here imports Ursina.

## Tasks

- [x] Settings file and loader, with checks and tests.
- [x] `water_mask` with tests on small synthetic images: blue areas become water; a thin blue line is removed; white text inside water is filled; land colours stay land.
- [x] `tile_fractions` with tests: a half-water image gives about 0.5 for a hex on the divide; edge tiles count only their on-image part; off-image tiles get nothing.
- [x] `surface_for`, rounding, `merge` (replace own records, keep others, list conflicts), with tests.
- [x] `layer_writer` with tests: output passes the schema and reloads to the same records; file layout is stable.
- [x] Report and preview; the command with `--dry-run`; Pillow as a direct dependency; Poetry script.
- [x] Run it on the scratch dataset; review the preview and the app (coastlines against the underlay at 30% tile opacity, the Great Lake of Bye, islands, rivers not counted); tune settings if needed; commit the data and report.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of the importer modules.
- [x] Docs: roadmap, CLAUDE.md, READMEs, ADR-007 note (where import settings and reports live); this document → Done with an outcome section.

## Out of scope

- Elevation hints, terrain types or any other extraction (ADR-007, later)
- Coastlines drawn as lines (derived from `surface`, later)
- Telling lakes from seas; depth
- Importing into the test bed

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- `saskan-import-land-water --dry-run` writes the report and preview and changes no layer file; without it, the scratch dataset's two layers are filled and load cleanly.
- In the app, the scratch dataset's `surface` and `water_fraction` match the map's coasts and lakes at L0 resolution; rivers and coloured border lines do not show as water.
- Re-running the import gives identical files; a hand-edited record from another source survives a re-import and appears in the report.

## Outcome

- 582 tests pass (536 before): 46 new importer tests, and the scratch-dataset test now checks that every tile has a value. The importer modules and the settings loader are at 100% coverage. black, mypy (strict) and pylint (10.00) are clean.
- **Scratch import:** all 2,081 tiles have values: 1,673 land, 231 water, 177 mixed, none off the image. `water_fraction` has 21 records (steps of 0.05) and `surface` has 3. The files are 377 and 283 lines. The import takes about 3.5 s.
- **Re-import:** running the import again gives byte-identical layer files. Tests confirm that a hand-edited record from another source survives and is listed in the report, and that the old files are restored if the new ones fail to load.
- **Checked on screen:** the coasts, the Great Lake of Bye, the eastern island and the south-eastern islets match the underlay at 30% tile opacity. Rivers and coloured border lines do not count as water.

Notes:

- **Tuning:** the first dry run counted the blue dashed border in the north-west as water, because it shares the sea's hue. Water is dark (value below about 125; the lake goes down to 30) and the line is bright (160–180), so `value_max` dropped from 200 to 140. That removed the line and changed no coast.
- **Preview size:** the preview is saved with a 64-colour palette (`[preview] colours`), which cuts it from 944 KB to 372 KB with no loss for review.
- **Mask edges:** the square filters leave small stepped edges along some coasts in the preview. At 40 km tiles this does not change any value enough to matter.
- **Wetlands:** the greyish marsh east of the lake and around Pavanoa comes out as land or mixed. Telling wetlands apart is later work, like lakes versus seas.
