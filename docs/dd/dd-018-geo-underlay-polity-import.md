# DD-018: Geographic Underlay and Polity Border Import

**Status:** Done — 22-Dec-2026
**Type:** Feature - Infrastructure (importers, image loading), Data (sources, scratch polities), Presentation (underlay)
**Branch:** `develop`
**Design:** ADR-007 (import tooling), ADR-008 and its DD-017 amendment (zones, open sea), DD-010 (underlay), DD-012 (land/water importer), DD-017 D6–D7 (one underlay; polity border import)

---

## Overview

Two new Inkarnate exports are in `docs/references/`. Both are the same canvas as `Saskan_map.jpg` (3072 × 2304, pixel-aligned; checked by comparing the images):

| File | What it shows |
| --- | --- |
| `Saskan_geo_only_map.webp` | The plain geographic map: no borders, labels or icons, except the scale bar, which stays for now |
| `Saskantinon_and_neighbors.webp` | The geographic map with land borders (solid), zone borders at sea (dotted) and eight land and zone labels |

This DD does three things:

1. It makes the geo map the app's one underlay.
2. It re-runs the land/water import against the geo map, skipping the scale bar through an **ignore rectangle**.
3. It adds a **polity border import** that fills the `scratch` dataset's `polity` layer from the lands map.

## Decisions

### D1. Image files

- Move both WebP files to `map_data/references/`, keeping their names. Nothing stays under `docs/references/`.
- `Saskan_map.jpg` stays in `map_data/references/`. It is the labelled map with towns, which will be useful for the later map labels work. It is no longer the underlay.

### D2. The underlay becomes the geo map

- `source.saskan_map` keeps its id but points at `references/Saskan_geo_only_map.webp`, with an updated date and notes, in `scratch` and in `testbed`. The alignment numbers stay the same.
- Keeping the id means the existing `scratch` land/water records belong to the same source, so the re-import replaces them cleanly (DD-012 D7).
- **WebP needs Pillow.** Panda3D 1.10 cannot read WebP. `UnderlayView` therefore opens the file with Pillow (converted to RGB) and hands the image to Ursina's `Texture`, so any format Pillow reads will work. The view still receives a path.

### D3. Ignore rectangles on an image source

The scale bar is not geography, and it is on both images. Ignored areas belong to the **image**, not to one importer, so they go on the source entry:

```toml
[sources.image]
file = "references/Saskan_geo_only_map.webp"
width_px = 3072
height_px = 2304
km_per_px = 0.641
origin_px = [1536, 1152]
ignore_px = [[2580, 1785, 2995, 1875]]   # scale bar: [left, top, right, bottom], right/bottom excluded
```

- **Model:** `ImageAlignment` gains `ignore_px: tuple[PixelBox, ...] = ()`. Boxes must lie within the image and have `left < right` and `top < bottom`. These are checked by the source schema (four integers of at least 0) and by the model (bounds and order).
- **Importers:** every importer leaves ignored pixels out of a tile's count. A tile's share is taken over the pixels that are both inside its hex and not ignored. A tile that is wholly ignored gets no value and is counted in the report. The scale bar box is about 266 × 58 km; tiles are 40 km across, so none is expected to be wholly ignored.
- **The app** still draws the whole image, scale bar included.
- The report lists the ignore boxes used.

### D4. Land/water re-import

- `saskan-import-land-water` reads the geo map, honouring `ignore_px`. The colour settings stay the same, because the painting is the same; the mask cleaning may be relaxed, since there are no labels over the sea.
- The report gains one line: the number of tiles whose `surface` changed from the previous import. Most changes are expected along the old label and border lines.

### D5. A new source for the lands map

In `scratch/sources.toml`:

- add `source.saskan_lands` (name tag, date, notes);
- point its `[sources.image]` at `references/Saskantinon_and_neighbors.webp`, with the same alignment and the same `ignore_px`.

Polity records cite this source, so a re-import replaces only its own records.

### D6. The `scratch` polity catalog (hand-written)

`scratch/polities.toml` lists the entries the lands map shows, with no regions or provinces yet:

| Id | Level | Boundary |
| --- | --- | --- |
| `land.saskantinon`, `land.komikol`, `land.wesshewen`, `land.ilyushan`, `land.aranzen` | land | firm |
| `zone.krunkinotto`, `zone.cushan_wilds`, `zone.forgh`, `zone.remarii_islands` | zone | loose |

- Glossary names are added for the new entries ("The Forgh", "Remarii Islands", and so on).
- The catalog is written by hand, not by the importer, so the catalog stays the master copy and stays thin.

### D7. The polity border importer

The command is `poetry run saskan-import-polities [--dataset scratch] [--dry-run]`, with the wrapper `tools/dev/import_polities`. Its settings are in `infrastructure/config/import_polities.toml`, which gets a schema and a `#:schema` line, as DD-016 does for the other config files.

The steps, all with Pillow, at a configurable working scale (default 0.5, about 1.3 km per pixel):

1. **Border lines.** A pixel is a line where the lands map is darker than the geo map by at least `darker_by` and its value is at most `value_max`. Comparing the two images is reliable because they are pixel-aligned. Labels also come out as line pixels; they only make small holes inside areas. The mask is then thickened by `close_px` to seal small gaps.
2. **Barriers.** These are the line pixels, plus water (the DD-012 `water_mask` of the geo map), plus the ignore boxes.
3. **Seeds** come from the settings and name catalog ids:
   - `[[seeds]] polity = "land.saskantinon", at_px = [[1400, 820]]`: a flood fill from each point, over land, stopping at barriers. A polity may have several points.
   - `[[seeds]] polity = "zone.remarii_islands", box_px = [[x0, y0, x1, y1]]`: every land pixel in the box that no fill has reached. This suits island groups, where one point per island would be tedious.
   - An unknown polity id, or a point on a barrier, is an error that names the seed.
4. **Tiles.** Each L0 tile counts the labelled pixels inside its hex, leaving out ignored ones.
   - A tile with no labelled land, such as open sea, gets **no record**: the open-sea rule from DD-017.
   - Any other tile gets the polity with the most pixels. Its *purity* is that polity's share of the labelled pixels.
5. **Writing.** The importer merges the new records into `layers/polity.toml` with the DD-012 `merge`: hand-entered records from other sources are kept and never overwritten. It then reloads the dataset to check it, as DD-012 does.

**Not read:**
- **Dotted zone lines.** They lie only at sea, and water already parts the Forgh from Cushan Wilds and the Remarii Islands.
- **Solid lines at sea.** Territorial waters are not inferred.

### D8. Report and preview

`imports/polities.md` lists:
- the images, the ignore boxes and the seeds;
- tiles per polity;
- tiles below `review_below` purity (default 0.7), as `tiles = [...]` lists ready to paste;
- land tiles that no seed reached;
- conflicts with hand records.

`imports/polities_preview.png` shows the filled areas in generated colours, with the line mask over them. It uses a small palette, like the land/water preview.

### D9. Expected accuracy

These figures are from the prototype run on the earlier PNG:

- **Inland tiles:** correct.
- **Tiles on a border:** about 10–13% of the roughly 2,100 tiles. The majority rule should match what the map intends for about 90–95% of them.
- **Overall:** about 97% or better, before review.

The report's review list is the way to find the rest.

## Changes

| Where | Change |
| --- | --- |
| `map_data/references/` | Both WebP files moved here |
| `scratch/`, `testbed/` `sources.toml` | `source.saskan_map` → geo map, `ignore_px`; `scratch` adds `source.saskan_lands` |
| `scratch/polities.toml`, `glossary/en.toml` | Catalog D6, names |
| `scratch/layers/surface.toml`, `water_fraction.toml`, `polity.toml`, `imports/` | Re-imported and imported data, reports, previews |
| `domain/models/catalog.py`, `data/schemas/sources.schema.json`, `map_repository.py` | `ignore_px` |
| `presentation/entities/underlay_view.py` | Open the image with Pillow |
| `infrastructure/importers/` | `pixels.py` (shared hex pixel counting with ignore boxes, moved out of `land_water.py`), `polities.py`, `polity_report.py`, `run_polities.py`; `land_water.py` and `report.py` honour `ignore_px` and count changes |
| `infrastructure/config/` | `import_polities.toml`, schema, loader |
| `pyproject.toml`, `tools/dev/import_polities` | Script and wrapper |
| Tests | Ignore boxes (model, schema, pixel counting), line mask, fills and seed errors, tile majority and purity, settings, a run on a small synthetic dataset and image pair |
| Docs | Data guide (§3.4 the geo underlay, `ignore_px`; §3.5 the polity import; commands; messages); ADR-007 note; roadmap; `CLAUDE.md`; `docs/README.md` |

## Out of scope

- Regions and provinces: each needs its own clean layer.
- Territorial waters.
- Map labels and icons.
- A trace overlay.
- Polity data for `testbed`, which stays hand-made.

## Outcome

Implemented as decided, with the recommended answers. Refinements made while running it on the real maps:

- **Line brightness:** lines are lighter where they cross pale ground (value up to about 110), so `value_max` is 120. `darker_by` (30) does the real work.
- **Edge frame (`edge_px`, 12 px):** border lines stop a few pixels short of the image edge, so areas leaked round their ends. A thin frame round the image is now a barrier too.
- **Label tiles:** big labels cover whole tiles, so the fill cannot reach them. A land tile the fill missed now takes its neighbours' polity, when at least three of them have one and all agree. The report lists these tiles separately.
- **Tiles under the scale bar:** contrary to D3's estimate, 4 sea tiles lie wholly inside the box, because it is taller than a tile. They were given `water` by hand (source `source.scratch`), and a re-import keeps them.
- **Code shared by both importers:** `importers/files.py` (the command runner, safe layer writing, reports) and `importers/pixels.py` (pixel counting with ignore boxes).

Results on `scratch`:

- **Land/water:** 9 tiles changed against the old map, all along the old label and border lines.
- **Polity import:** 1,861 tiles got a polity: Saskantinon 1,305, Komikol 195, Ilyushan 101, Aranzen 68, Cushan Wilds 55, the Forgh 48, the Krunkinotto 29, Wesshewen 26, Remarii Islands 20. 14 label tiles were filled from their neighbours. 35 border tiles (about 2%) are listed for review.
- **Left for the author:** 3 tiles, the small island in the southern bay. The Saskantinon–Komikol line is broken by water there, so its owner is not clear from the map.

Checks: 736 tests passed, with 100% coverage of the importer modules; mypy and pylint (10.00), black and isort are clean; doctests pass; `saskan-check-data` is OK for both datasets; the app shows the WebP underlay and the polity layer on `scratch`.

## Open questions (answered)

1. **Where ignore boxes live:** on the image source (D3), or in each importer's settings? *Recommend the source*: both images carry the scale bar, and a third importer would need the box too.
2. **Several seed points per polity, and seed boxes:** both are needed for the Komikol and Aranzen islands and the Remarii Islands. *Recommend both*, as in D7.
3. **Zones `loose`, lands `firm`** in the scratch catalog? *Recommend yes*: it matches the dotted and solid lines on the lands map.
4. **Working scale 0.5:** this keeps the pure-Python flood fill to a few seconds. Line positions are still about 1.3 km against 40 km tiles. *Recommend 0.5*, in the settings.
