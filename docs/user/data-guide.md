# Guide to Saskan Grid Data

How to read, write and check the map data of Saskan Grid by hand. You need to know the Saskan Lands and be comfortable with VS Code, a terminal and git. Nothing else is assumed, and [section 10](#10-words-used-in-this-guide) explains the technical words.

Contents:

1. [The map in one page](#1-the-map-in-one-page)
2. [What lives where](#2-what-lives-where)
3. [How each part is meant to work](#3-how-each-part-is-meant-to-work)
4. [Inside a dataset](#4-inside-a-dataset)
5. [Finding tiles](#5-finding-tiles)
6. [Making a change](#6-making-a-change)
7. [Extending the data model](#7-extending-the-data-model)
8. [Help from scripts and AI](#8-help-from-scripts-and-ai)
9. [Quick reference](#9-quick-reference)
10. [Words used in this guide](#10-words-used-in-this-guide)

---

## 1. The map in one page

- **Tiles.** The map is a grid of flat-topped hexes. At the current level, **L0**, each hex is 40 km across. A tile is named by two numbers, `[q, r]` (section 5). Finer levels (2 km, 100 m, 5 m) come later, and the same ideas apply to them. You can already look one level down. Select a tile and press Page Down: you see it as about 400 hexes of 2 km (**L1**). Each one holds the 40 km tile's values, and totals such as people are shared out by area. Page Up takes you back. L1 values can't be stored or edited yet, so the L1 `[q, r]` in the inspector are for looking only.
- **Layers.** A layer is *one property over the whole grid*: elevation, landform, which polity holds a tile, and so on. A layer file is a list of **records**; each record says "these tiles have this value, on these days, according to this source".
- **Catalogs.** Named things that layers point to: polities (lands, regions, provinces), districts, sources. A catalog entry has an **id** such as `province.kahilaqor`. Layers store the id, never the name.
- **Names and text.** No display text is stored in the data. Every name is a **tag** (`province.kahilaqor.name`), and the **glossary** for a language gives the text ("Kahilaqor"). Change the glossary and the whole app speaks another language.
- **Time.** Days are whole numbers. Anything can be limited in time with `valid_from` (first day it holds) and `valid_to` (first day it no longer holds). Leave them out and it holds always.
- **Sources.** Every record says where it came from, so you can always tell hand-entered lore from an import, and re-run an import without touching your own work.
- **Real units only.** Store km, m, people, fractions — never "3 movement points per hex" or "population level 2". A value must mean the same thing whatever the hex size.

The app reads all of this at start-up and draws one layer at a time; Tab switches layers, `]` and `[` step through days.

## 2. What lives where

Everything is under `apps/saskan_grid/map_data/`. Each item is labelled:

- **Settings** — shapes how data is read; rarely changes.
- **Lore data** — the Saskan content; yours to fill in.
- **Generated** — rebuilt by a command; never edit by hand.

| Item                            | Label                    | What it is                                                                                                                                                                                                               |
| ------------------------------- | ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `registry.toml`                 | Settings                 | The list of layers that may exist, and what each one holds (number with unit, list of values, catalog ids).                                                                                                              |
| `glossary/en.toml`              | Settings + lore data     | Display text by tag for English. The `[ui]`, `[key]`, `[unit]`, `[category]` sections are interface text (settings); place names (`[land]`, `[region]`, `[province]`, `[district]`) and layer value names are lore data. |
| `references/`                   | Lore data                | Reference images from Inkarnate: the geographic map (the underlay), the lands map (for the polity import) and the labelled map `Saskan_map.jpg`. Pictures only; a source entry says how each is aligned.                  |
| `<dataset>/`                    | —                        | One folder per dataset: `scratch` (the whole map; the one the app opens) and `testbed` (12 × 12 hexes, used by the tests; not canon).                                                                                    |
| `<dataset>/dataset.toml`        | Settings                 | The dataset's grid level, the area it covers, which image is drawn underneath, notes.                                                                                                                                    |
| `<dataset>/sources.toml`        | Lore data                | Where data came from: hand entry, an image, a document.                                                                                                                                                                  |
| `<dataset>/polities.toml`       | Lore data                | Lands, regions and provinces, their names over time, and which belongs to which. Optional.                                                                                                                               |
| `<dataset>/districts.toml`      | Lore data                | Named areas outside the polity ladder: hinterlands, cultural or historical areas. Optional.                                                                                                                              |
| `<dataset>/layers/<layer>.toml` | Lore data (or generated) | One file per layer. Imported layers (today `surface` and `water_fraction` in `scratch`) are generated; see 3.5.                                                                                                          |
| `<dataset>/imports/`            | Generated                | Import reports (`land_water.md`) and preview images. Read them; don't edit them.                                                                                                                                         |

Settings outside `map_data/`, in `apps/saskan_grid/src/saskan_grid/infrastructure/config/`:

| File                     | What it sets                                                                            |
| ------------------------ | --------------------------------------------------------------------------------------- |
| `app.toml`               | Which dataset the app opens, and the glossary language                                  |
| `display.toml`           | Colours (also per layer value), keys, starting view, camera                             |
| `grid.toml`              | Hex sizes per level (L0 40 km, L1 2 km). **Don't change** `across_flats_km`: every tile would be renumbered |
| `import_land_water.toml` | How the land/water import reads colours from the map image                              |
| `import_polities.toml`   | How the polity import finds border lines, and where each land's or zone's area starts   |
| `import_polities_regions.toml` | The same for the regions map: where each region's area starts                     |

These files are checked the same way as the data files: VS Code underlines a mistake as you type, and the app stops at start-up with the file and the setting named. A misspelt setting is an error, not silently ignored.

## 3. How each part is meant to work

### 3.1 Registry, glossary and `dataset.toml` — three different questions

| File               | Answers                                          | Example                                          |
| ------------------ | ------------------------------------------------ | ------------------------------------------------ |
| `registry.toml`    | *What can be recorded?*                          | "`landform` is one of plains, hills, mountains…" |
| `glossary/en.toml` | *What is it called (in English)?*                | "`landform.hills` is shown as *Hills*"           |
| `dataset.toml`     | *Which part of the world is this dataset about?* | "level L0, from 985 km west to 985 km east…"     |

The registry is shared by every dataset; a dataset uses whichever registry layers it has files for. The glossary is shared too, one file per language.

### 3.2 The glossary and languages

A tag is a dotted name. In the glossary, a section plus a key make the tag:

```toml
[landform]
hills = "Hills"              # tag landform.hills

[province]
kahilaqor.name = "Kahilaqor" # tag province.kahilaqor.name
```

- Text in `{braces}` is filled in by the app: `inspector.title = "Tile [{q}, {r}]"`. Keep the braces as they are when translating.
- A tag with no text shows up in the app as the tag itself (`province.kahilaqor.name`). That never breaks anything, and `saskan-check-data` lists such tags as warnings.
- Names that change over time are separate tags: `test_fatunik.name` until day 500, `test_fatunik.later_name` after (see 4.3).

**Adding a language** (Spanish, say):

1. Copy `glossary/en.toml` to `glossary/es.toml`.
2. Translate the text on the right of each `=`; leave tags (left of `=`) and `{fields}` alone.
3. In `app.toml`, set `[i18n] language = "es"`.
4. Run the app. Anything not yet translated shows as its tag, so you can translate a bit at a time.

Names as different speakers would say them (a Fatunik name for a Kahila place) are *not* a glossary matter; they belong to the lore-graph prototype.

### 3.3 Sources

Every record names a source: either once at the top of a layer file (`source = "..."`, used by all its records) or per record. A source entry has an id, a name tag, a date (when it was entered or made, `YYYY-MM-DD`) and notes. Good practice:

- one source per *origin*: "hand entry, from the Kahila notes", "Inkarnate map", "AI draft from the province list, reviewed";
- imports use their own source, so a re-import replaces only its own records (3.5).

### 3.4 References: images under the map

An image becomes usable when a source entry aligns it to the world (km east and north of the map centre):

```toml
[sources.image]
file = "references/Saskan_geo_only_map.webp"   # relative to map_data/
width_px = 3072
height_px = 2304
km_per_px = 0.641                    # from the map's 250 km scale bar
origin_px = [1536, 1152]             # pixel [column, row] at the world origin
ignore_px = [[2580, 1785, 2995, 1875]]   # optional: boxes importers skip
```

`ignore_px` lists boxes that are not geography, such as the scale bar: `[left, top, right, bottom]` in pixels, as an image editor shows them. Importers leave these pixels out. A tile that lies wholly inside a box gets no value from an import; give it one by hand. The app still shows the whole image. Any format Pillow reads works (JPEG, PNG, WebP).

`dataset.toml` names which image source is drawn under the tiles (`underlay = "source.saskan_map"`); `u` in the app steps the tiles' opacity so the image shows through.

There is only one underlay: the plain geographic map, with no borders, labels or icons. The app draws those from the data. Other images are for importers to read, not for showing.

Any image covering the same area at the same scale can be added the same way. Useful ones to export from Inkarnate later:

- **single layers**: water only, mountains only, forest only, labels only;
- **filtered copies**: high contrast, posterised to a few colours, blurred, so an importer can read regions reliably;
- **hand-painted masks**: paint a province or a forest in one flat colour on a copy of the map, and an importer can turn it into tiles.

Exports at the same pixel size need no new alignment; a different size needs its own `km_per_px` and `origin_px`.

### 3.5 Imports

An importer reads an outside source and writes layer files. There are two:

```bash
poetry run saskan-import-land-water            # into the scratch dataset
poetry run saskan-import-polities              # into the scratch dataset: the lands
poetry run saskan-import-polities --settings import_polities_regions   # the regions
# add --dry-run to either: report only, change nothing
```

- **Land and water** reads the water colour of the underlay and fills `surface` (land, water, mixed) and `water_fraction` (0–1) for every tile. Its report says how many tiles changed since the last run.
- **Polities** compares the lands map with the underlay: where the lands map is clearly darker, there is a border line. From each **seed** in `import_polities.toml`, it fills an area over land, stopping at lines, water and ignore boxes. Each tile gets the land or zone holding most of it in the `polity` layer. Open sea gets no record (4.3). The polities themselves are written by hand in `polities.toml`; the import never changes that file.
- **One polity import per map.** Each border map (lands, regions, later provinces) has its own settings file, named with `--settings`: a name in `infrastructure/config/`, or a path. The report is named after it: `import_polities_regions.toml` writes `polities_regions.md` and `polities_regions_preview.png`.

Both write a report and a preview image to `<dataset>/imports/`. Read the polity report after each run:

- **To review** lists tiles split between two areas, as `tiles = [...]` lines ready to paste. The tile went to the larger part; change it by hand if that is wrong.
- **Filled from their neighbours** lists tiles under a big label, which the fill cannot enter. They took the land or zone all their neighbours share.
- **Land no seed reached** lists land with no seed. Add a seed point (or a box, for islands or for land cut up by a label), or give the tiles a polity by hand. A record the tile already has is kept.
- **Refined** lists tiles that moved here from a broader record of another source, e.g. `land.saskantinon` → `region.arq`. This is normal for a regions import.
- **Agrees, already more specific** counts tiles another source already holds with the same value, or with a polity within this one. They are kept; nothing to do.
- **Conflicts** lists tiles another source holds with a value that does not fit, as `held → imported`. A region over the wrong land shows up here. Check the maps or the memberships in `polities.toml`.
- **No longer covered** lists tiles this import held before but now has no area for. Their old land record is gone, so re-run the broader import (the lands) to fill them.

A seed point that lies on a line, a label or water is an error. So is a point inside an area another seed has already filled: that means a border line has a gap.

Rules every importer follows:

- **It owns only its own records**, marked with its source. Records you entered by hand (with another source) are kept; if they cover the same tiles, the import reports a conflict and leaves your record in place.
- **Except: a polity import refines broader records.** If another source's record says `land.komikol` and this import finds `region.komikols_islands`, a region within that land, the tile moves to this import. This applies to hand records too, but only to records with no `valid_from` / `valid_to`: dated records are history and are never changed. So the lands and regions imports can run in either order; the values come out the same. (Tiles both maps agree on keep the source that wrote them first.)
- **After an import, the data files are the master copy.** The image is not read again until you re-run the import.
- **The result is checked** by loading it; if it fails, the old files are restored.

The settings are in `import_land_water.toml`, `import_polities.toml` and `import_polities_regions.toml`, with comments.

### 3.6 Layers

A layer has a **kind**:

| Kind   | Value                                           | Example                                |
| ------ | ----------------------------------------------- | -------------------------------------- |
| `num`  | A number with a unit                            | `value = 3100.0` (m)                   |
| `enum` | One word from the registry's list               | `value = "hills"`                      |
| `ref`  | One catalog id, or `"none"` (known to be empty) | `value = "province.kahilaqor"`         |
| `refs` | A list of catalog ids                           | `value = ["district.a", "district.b"]` |

and an **aggregate rule**. This says how values combine when the map is viewed at a coarser level: `sum` for totals, `mean` for things like height, `mode` for the most common value, `union` for lists.

**Layers today:**

| Layer            | Kind                                                           | Holds                                                                                                                 | Aggregate |
| ---------------- | -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- | --------- |
| `elevation_m`    | num, m (−500 to 9,000)                                         | Height of the land, or sea floor                                                                                      | mean      |
| `water_fraction` | num, fraction (0–1)                                            | Share of the tile covered by water                                                                                    | mean      |
| `surface`        | enum: land, water, mixed                                       | What the tile mostly is; mixed = coast                                                                                | mode      |
| `landform`       | enum: plains, hills, mountains, plateau, valley, basin, desert | Shape of the land                                                                                                     | mode      |
| `polity`         | ref → polities                                                 | The most specific polity holding the tile (a province, or a land with no known provinces); `"none"` = known unclaimed | mode      |
| `claims`         | refs → polities                                                | Polities claiming the tile without holding it (drawn as hatching)                                                     | union     |
| `districts`      | refs → districts                                               | Named areas the tile is in; a tile may be in several                                                                  | union     |

**Planned** (from the design records; none of these can be entered yet):

| Layer or catalog                  | Holds                                                  | What it needs first                                   |
| --------------------------------- | ------------------------------------------------------ | ----------------------------------------------------- |
| `relief_m`                        | Height difference within a tile (how rugged)           | Registry entry only                                   |
| `biome`                           | Forest, grassland, tundra, …                           | Registry entry only                                   |
| `depth_m`                         | Water depth                                            | Registry entry only                                   |
| `water_body` + water-body catalog | Which sea or lake a water tile belongs to              | Catalog: a DD                                         |
| Rivers                            | River segments along tile edges, with class and flow   | Edge data: a DD                                       |
| Roads                             | Which sides of a tile a road crosses; class, condition | Road data: a DD (overlaps the network prototype)      |
| Settlements catalog               | Named towns with population                            | Catalog: a DD                                         |
| `rural_density`                   | People per km² of land outside named settlements       | Registry entry only (unit `people_per_km2`)           |
| `settlement_pattern`              | Mix of farmsteads, hamlets, villages, …                | A new "mix" kind: a DD                                |
| `composition`                     | Mix of population groups, e.g. 70% / 30%               | A new "mix" kind and a population-group catalog: a DD |
| `marine_` counterparts            | The same for undersea peoples (`marine_density`, …)    | As above                                              |

Notes gathered now in the shape of these layers (people per km², shares that add up to 1, real km) will drop straight in later.

### 3.7 Time

- Days are integers; the app starts on day 0 (`display.toml`).
- `valid_from = 1000` means from day 1000 on; `valid_to = 1000` means up to and including day 999.
- Two records for the same tile in the same layer may not hold on the same day. A change is written as two records that meet:

```toml
[[records]]
tiles = [[0, -1]]
value = "region.kahila_lands"
valid_to = 1000          # until the occupation

[[records]]
tiles = [[0, -1]]
value = "region.fatunik_dominion"
valid_from = 1000
```

- A tile with no record on a day shows "No data". That is different from `"none"` (known: nobody holds it).

## 4. Inside a dataset

Every file starts with a `#:schema` line. Leave it in: it is what lets VS Code check the file (section 6).

### 4.1 `dataset.toml`

```toml
level = "L0"                      # grid level; must exist in grid.toml
notes = "Scratch dataset covering the whole Inkarnate map. Not canon."
underlay = "source.saskan_map"    # optional: image source drawn under the map

[extent]                          # area covered, km from the map centre
min_x_km = -985.0                 # west
min_y_km = -739.0                 # south
max_x_km = 985.0                  # east
max_y_km = 739.0                  # north
```

Every hex whose centre lies inside the extent is part of the dataset. Tiles outside it may not appear in any layer.

### 4.2 `sources.toml`

```toml
[[sources]]
id = "source.kahila_notes"        # id, used by records
name = "source.kahila_notes.name" # name tag, text in the glossary
date = "2027-01-05"               # when made or entered
notes = "Province borders from the Kahila notebook, pages 3-7."
# optional [sources.image] table: see 3.4
```

### 4.3 `polities.toml`

```toml
[[polities]]
id = "province.test_fatunik"      # level.name
level = "province"                # land, region, province or zone
boundary = "firm"                 # firm or loose (drawn fainter)
title = "polity_title.dominion"   # optional: a title tag
names = [                         # name tags over time; may not overlap
    { name = "province.test_fatunik.name", valid_to = 500 },
    { name = "province.test_fatunik.later_name", valid_from = 500 },
]
# optional valid_from / valid_to: when the polity exists

[[memberships]]
child = "province.kahilaqor"      # belongs to...
parent = "region.kahila_lands"    # ...this region (or straight to a land)
valid_to = 1000                   # optional, as for records
```

- Provinces belong to a region or directly to a land; regions belong to a land.
- A **zone** is a named area outside the lands that is not a land itself, such as the Krunkinotto or Cushan Wilds (`id = "zone.cushan_wilds"`, `level = "zone"`). A zone stands alone: no memberships either way. Zones are usually `loose`.
- A child's memberships may not overlap in time, and must lie within both polities' own existence.
- Borders are worked out from the `polity` layer and these links. The levels are checked in the order land, zone, region, province, and the first level where two tiles differ sets the line. A land next to a zone gets a land border. Between two zones, or a zone and unclaimed land, a lighter zone line is drawn.
- **Water tiles:** give a sea tile a polity only if it is territorial water. Open sea gets **no** `polity` record: then no line is drawn along the coast. Do not mark open sea `"none"`: that draws a border along every coast.
- **Lands beyond the map:** a land may run past the edge of the dataset. Its tiles simply stop there, and no border is drawn at the edge.

### 4.4 `districts.toml`

```toml
[[districts]]
id = "district.test_hinterland"
kind = "district_kind.hinterland" # a tag; add kinds freely, with glossary text
official = false                  # has it official standing?
boundary = "loose"                # firm or loose
names = [{ name = "district.test_hinterland.name" }]
# optional valid_from / valid_to
```

### 4.5 `layers/<layer>.toml`

```toml
layer = "landform"                # must match the file name and a registry layer
grid = "L0"                       # must match the dataset's level
source = "source.testbed"         # default source for every record (optional)

[[records]]
tiles = [
    [2, 1], [2, 2], [2, 3], [2, 4], [2, 5], [3, 1], [3, 2], [3, 3],
    [3, 4],
]
value = "desert"
# optional: source = "...", valid_from = ..., valid_to = ...
```

- A record needs at least one tile; a tile may appear only once in a record.
- Group tiles that share a value into one record; any order works. Eight per line is the house style (the importer writes it that way).
- A layer with nothing in it yet is `records = []`.
- `ref` layer values must be ids in the catalog the registry names; `refs` values are lists of them.

## 5. Finding tiles

**Click a hex.** The inspector (top right) shows `Tile [q, r]`, which is exactly what goes in a `tiles` list. It also shows the tile's position in km from the map's north-west corner, and every layer's value, source and days.

**How q and r run** (flat-topped hexes, 40 km across):

- **q is the column**, counting east. Each column is about 34.6 km east of the last. `q = 0` is the column through the map centre.
- **r counts south within a column.** `[q, r + 1]` is the hex directly south of `[q, r]`.
- Going **east along a column of q** keeps r, but each step east also moves half a hex south. So `[q + 1, r]` is south-east and `[q + 1, r - 1]` is north-east. A line "straight across" the map loses one r every two columns.
- The six neighbours of `[q, r]`: north `[q, r-1]`, north-east `[q+1, r-1]`, south-east `[q+1, r]`, south `[q, r+1]`, south-west `[q-1, r+1]`, north-west `[q-1, r]`.

**Use the map underneath.** Press `u` until the tiles are faint, find the coast, river or border on the Inkarnate map, and click along it. Many shapes are then easy to fill in by pattern: a column run is `[q, r1]` to `[q, r2]`; a block is several column runs.

**Let a script do the listing** (section 8), for rings, blocks or "everything within N tiles".

**Collect tiles on the map.** On the whole map (not inside a Page Down patch):

- **Shift+click** a tile to mark it; Shift+click it again to unmark it.
- **Shift+drag** to mark every tile you pass. A drag that starts on a marked tile unmarks instead, so the same stroke undoes a mistake.
- The top line counts them: `12 collected`.
- **C** copies the list, sorted and eight per line like the layer files, with a comment saying where it came from:

  ```toml
  # 5 tiles from scratch (L0), collected 2026-12-22
  tiles = [
      [-3, 0], [-3, 2], [-2, 2], [1, 2], [1, 3],
  ]
  ```

  It goes to the clipboard, to the terminal, and to `<dataset>/imports/collected_tiles.toml` (replaced on each copy), so it is never lost. Paste it into a record and add the `value`. The clipboard command is set in `app.toml` `[clipboard]` (`xclip` here; `["wl-copy"]` or `["pbcopy"]` elsewhere; `[]` skips the clipboard).
- **Shift+C** clears the marks. Escape never does.

**Measure distances.** Drag with the left mouse button: a line shows the straight-line km and the number of tiles between its ends, e.g. `412 km · 10 tiles`. Escape clears it.

## 6. Making a change

### 6.1 Edit

Open the file in VS Code with **Even Better TOML** installed. Thanks to the `#:schema` line, it underlines mistakes as you type: a misspelt key, a word where a number belongs, a polity level that doesn't exist. It also suggests completions.

- **Don't use "Format Document" on data files.** Even Better TOML's formatter puts one tile per line and moves comments. Format-on-save is off by default in VS Code; keep it that way for TOML.
- Add `# comments` freely: why a border runs where it does, which note a value came from.

### 6.2 Check

```bash
poetry run saskan-check-data                    # every dataset
poetry run saskan-check-data --dataset testbed  # one
```

or, from any folder, `tools/dev/check_data` (same options; sets up the Python environment if needed).

A **dataset** is any folder directly inside `map_data/` that holds a `dataset.toml`, so a new dataset folder is checked as soon as it exists. Other folders (`glossary`, `references`) are skipped.

You get, per dataset, either a summary:

```text
testbed: OK
  level L0, 144 tiles
  layers:
    claims              1 record, 9 tiles
    ...
  polities 12 (10 memberships), districts 2, sources 2
```

— check the counts went up by what you added — or the first problem found:

```text
testbed: ERROR
  .../testbed/layers/landform.toml: record 1: layer landform: value must be one of plains, hills, ..., got 'swamp'
```

Fix it and run again; the next problem, if any, shows then. Warnings list glossary tags with no text; they don't fail the check.

### 6.3 Look

```bash
poetry run saskan-grid                      # the dataset named in app.toml (scratch)
poetry run saskan-grid --dataset testbed    # another one
```

Tab to the layer, step to the right day with `]` / `[`, click a few tiles and read the inspector.

### 6.4 Review and keep

```bash
git diff                       # what changed, line by line
git add -p                     # pick what to keep
git commit -m "Kahila province borders from the notebook"
```

`git checkout -- <file>` throws away changes to a file you haven't committed.

### 6.5 What the messages mean

Messages name the file, then the record (counted from 1) or the place in the file, then the problem. Days are shown as written in the file, e.g. `(valid_from 1000)`, or `(always)` when neither is given.

| Message (shortened)                                                           | Meaning                                                                                                | Fix                                                    |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | ------------------------------------------------------ |
| `invalid TOML: Invalid value (at line 12, column 9)`                          | Not valid TOML at all, e.g. `value = desert` without quotes                                            | Look at that line and column                           |
| `$.polities[3].level: 'regoin' is not one of [...]`                           | Wrong shape or value, found by the schema. `$.polities[3]` is the 4th polity (this part counts from 0) | VS Code underlines these too                           |
| `display.toml: $.camera: Additional properties are not allowed ('zom_step' was unexpected)` | A setting name the file doesn't have: usually a misspelling                         | Spell it as in the packaged file                       |
| `display.toml: $.colors.no_data: 'grey' is not a colour: use "#rrggbb" or "#rrggbbaa"`     | A colour not written as a hex code                                                  | Use a hex code, e.g. `"#808080"`                       |
| `record 1: layer landform: value must be one of ..., got 'swamp'`             | Value not in the registry's list                                                                       | Spell it as listed, or add it (7.1)                    |
| `record 1: layer elevation_m: value 13100.0 is outside [-500, 9000] m`        | Number out of range                                                                                    | Check the units                                        |
| `record 1: tile [40, 1] is outside the extent`                                | Tile not in the dataset's area                                                                         | Check q and r, or the extent                           |
| `record 1: tile [2, 1] is listed twice`                                       | Same tile twice in one record                                                                          | Remove one                                             |
| `record 2: layer landform: tile [-4, -3] (always) overlaps record 1 (always)` | A tile has two values on the same day                                                                  | Remove it from one record, or limit both in time (3.7) |
| `record 3: province.kahilaqorr is not in the polities catalog`                | Id misspelt or not in the catalog                                                                      | Fix the id, or add the entry                           |
| `record 1: source 'source.nope' is not in the sources catalog`                | Unknown source                                                                                         | Add it to `sources.toml`                               |
| `membership 3: unknown polity region.kahila_landz`                            | A link names a polity that doesn't exist                                                               | Fix the id                                             |
| `layer 'terrain' must be in a file named terrain.toml`                        | `layer =` doesn't match the file name                                                                  | Rename one of them                                     |
| `layer 'terrain' is not in the registry`                                      | Layer file for a layer the registry doesn't define                                                     | Add it to the registry (7.2)                           |
| `record (valid_from 5) lies outside district.test (valid_to 4)`               | A record uses a catalog entry on days the entry doesn't exist                                          | Adjust `valid_from` / `valid_to` on one of them        |
| `seed land.wesshewen at [1890, 30] lies on a border line, water or an ignore box` | A polity import seed point is on a line, a label or water                                         | Move the point a little into the area                  |
| `seed land.komikol at [...] lies in the area already filled for land.saskantinon: a border line has a gap` | Two areas run together                                                  | Look at the preview for the gap; close it on the map, or raise `close_px` |

## 7. Extending the data model

Most extensions are a few lines of data. Some need code, and a few need a design first.

**Ask first:** *is this about where things are and when?* Then it belongs here. Is it about relations instead? For example: who trades with whom, how peoples see each other, history, or roads as routes for travel and news. Then it may belong to the lore-graph or network prototypes. Raise it before building it here.

### 7.1 A new value for an existing list (no code)

Example: a `marsh` landform.

1. `registry.toml`: add it to `values` of `[layers.landform]` (lower case, letters, digits, `_`).
2. `glossary/en.toml`: under `[landform]`, add `marsh = "Marsh"`.
3. Optional, `display.toml`: under `[layers.landform]`, give it a colour; otherwise it gets a stable generated one.
4. Use it in `layers/landform.toml`; check; look.

Removing or renaming a value: first change every record that uses it, or the check fails.

### 7.2 A new layer of an existing kind (no code)

Example: `biome`, a list of words.

1. `registry.toml`:
   
   ```toml
   [layers.biome]
   category = "geographic"     # geographic, political, people, transport, cultural
   kind = "enum"               # num, enum, ref or refs
   values = ["forest", "grassland", "scrub", "tundra"]
   aggregate = "mode"          # num: sum or mean; enum, ref: mode; refs: union
   ```
   
   A number layer has `unit` (m, km, km2, people, people_per_km2, km_per_day, fraction) and optional `range = [min, max]` instead of `values`; a `ref` / `refs` layer has `catalog = "polities"` or `"districts"`.

2. `glossary/en.toml`: `[layer]` gets `biome.name = "Biome"`; a new `[biome]` section gets the value names.

3. Create `<dataset>/layers/biome.toml` with `layer = "biome"`, `grid = "L0"`, a source and records.

4. Check and look: the new layer appears in the Tab cycle.

For a number layer, choose `sum` only for amounts that grow with area (km² cultivated); anything per km², per tile or a share is `mean`.

### 7.3 A new unit or category (small code change)

Units and categories are fixed lists in the code and schemas. Ask for the addition; it is a short change with tests.

### 7.4 Things that need a design (DD) first

- a **new catalog** (settlements, water bodies, population groups);
- a **new polity level** or a change to the land → region → province ladder (zones stand outside it);
- a **new kind of value** (a mix of shares, as `composition` needs);
- **data on tile edges or corners** (rivers) or **through tiles** (roads);
- a **new import source type**.

Write down what you want to record and an example or two; that is the start of the DD.

## 8. Help from scripts and AI

Hand entry doesn't have to mean typing every tile. Whatever produces the data, the same rule applies: **give it its own source, run the check, look at it in the app, then commit.**

**Small Python snippets** can use the project's own hex functions. Run them with `poetry run python`:

```python
from saskan_grid.domain.models import HexCoord
from saskan_grid.domain.services.hex_math import in_range

centre = HexCoord.from_axial(0, -3)                 # [q, r]
tiles = sorted((t.q, t.r) for t in in_range(centre, 1))
print("tiles = [" + ", ".join(f"[{q}, {r}]" for q, r in tiles) + "]")
# tiles = [[-1, -3], [-1, -2], [0, -4], [0, -3], [0, -2], [1, -4], [1, -3]]
```

Also handy: `hexes_in_extent` (every tile in a km rectangle), `world_to_hex` (the tile at a km position), `distance` (tiles between two tiles).

**AI assistants** are good at:

- turning lore notes into draft catalog entries and glossary text ("make polity entries for these provinces of the Kahila Lands, in this format…", pasting a sample entry);
- tidying or regrouping a layer file (merging records with the same value, sorting tiles);
- writing a snippet like the one above for a shape you describe;
- explaining an error message in context;
- drafting a new importer modelled on the land/water one, for a new image layer (3.4);
- **reading feature names off map images.** The importers find *where* lines and labels are, never what a label says. To name what an import found, the AI agent reads the labels from the map image (or from cut-outs in an import report), proposes catalog ids and glossary text, and you confirm them. Export each map twice if you can, with and without labels, on the same canvas.

They are bad at inventing lore you haven't written, and at guessing tile coordinates from a description of the map. Treat output as a draft, and keep a source such as `source.ai_draft_kahila` until you have reviewed it; then change the source or keep it, as you prefer.

**Imports** suit anything that can be read from an image or a table consistently. If you find yourself entering the same kind of data from the same kind of source again and again, that is a candidate for an importer (and a DD).

## 9. Quick reference

| Task                        | Command                                                            |
| --------------------------- | ------------------------------------------------------------------ |
| Check all datasets          | `poetry run saskan-check-data`                                     |
| Check one                   | `poetry run saskan-check-data --dataset testbed`                   |
| Check from any folder       | `tools/dev/check_data [--dataset NAME]`                            |
| Run the app                 | `poetry run saskan-grid [--dataset NAME]`                          |
| Import land and water       | `poetry run saskan-import-land-water [--dataset NAME] [--dry-run]` |
| Import polities             | `poetry run saskan-import-polities [--dataset NAME] [--settings NAME] [--dry-run]` |
| Import from any folder      | `tools/dev/import_land_water`, `tools/dev/import_polities`         |
| Run the app from any folder | `tools/run/run_saskan_grid [--dataset NAME]`                       |
| See what changed            | `git diff`                                                         |

| In the app                 | Key                            |
| -------------------------- | ------------------------------ |
| Next / previous layer      | Tab / Shift+Tab                |
| Day forward / back         | `]` / `[` (100 days)           |
| Tile opacity (see the map) | `u`                            |
| Borders on / off           | `b`                            |
| Select a tile              | left click; Escape clears      |
| Measure a distance         | left drag; Escape clears first |
| Collect / uncollect tiles  | Shift+click or Shift+drag      |
| Copy / clear collected     | `c` / Shift+C                  |
| Descend into tile / ascend | Page Down / Page Up            |
| Keys                       | `h`                            |

Keys, colours and the day step can all be changed in `display.toml`.

A new dataset: copy an existing folder, change `dataset.toml` (extent, notes), empty the layers you don't want (`records = []`) or delete their files, and run the check.

## 10. Words used in this guide

| Word | Meaning here |
| --- | --- |
| **aggregate rule** | How a layer's values combine into a coarser tile: `sum`, `mean`, `mode` (most common) or `union` (all of them) |
| **catalog** | A list of named things, each with an id: polities, districts, sources |
| **dataset** | One folder of map data: `dataset.toml`, catalogs and layers |
| **enum** | A layer whose value is one word from a fixed list in the registry, e.g. `"hills"` |
| **extent** | The rectangle of the map, in km, that a dataset covers |
| **glossary** | The file for one language that turns tags into display text |
| **id** | The fixed name of a catalog entry, e.g. `province.kahilaqor`; never shown to players |
| **import** | Data read from another source (such as the painted map) by a program |
| **layer** | One property over the whole grid, e.g. landform |
| **level** | A grid size: L0 has 40 km hexes, L1 has 2 km hexes |
| **num** | A layer whose value is a number with a unit |
| **record** | One entry in a layer: these tiles have this value, on these days, from this source |
| **ref / refs** | A layer whose value is one catalog id (`ref`) or a list of them (`refs`) |
| **registry** | `registry.toml`: the list of layers that can exist, and what each may hold |
| **schema** | A description of a file's shape that VS Code and the check command test against |
| **seed** | A point (or box) where the polity import starts filling a land's or zone's area |
| **source** | Where a record came from: a note, the painted map, an import |
| **tag** | A dotted name for a piece of text, e.g. `province.kahilaqor.name`, looked up in the glossary |
| **tile** | One hex, named `[q, r]` |
| **validity** | The days a record holds: from `valid_from` (included) up to `valid_to` (not included) |
| **zone** | A named area outside the lands that is not a land itself, such as Cushan Wilds; a polity with no members |
