# ADR-007: Import Tooling for External Map Sources

**Status:** Approved 18-Dec-2026

## Context

Map data comes from hand entry and from varied existing sources: bitmap art (the Inkarnate map), vector drawings, spreadsheets and other tools. Each source type has its own format, quirks and reliability. Ad-hoc conversions would scatter that knowledge and make re-imports risky.

## Decision

### 1. One dedicated importer per source type

- Each source type gets its own importer, which outputs **project-native data**: layer values, catalog entries and network segments as defined in ADR-005.
- Importers belong to the infrastructure layer (`infrastructure/importers/`) and run as Poetry scripts (no Makefile).
- Each run produces an **import report**: what was created, skipped or flagged for review.

### 2. Project data is the master copy

- After import, the project's own data is the source of truth, and the original goes back to being reference material.
- Re-importing is an explicit act. An importer never silently overwrites a value that came from a different source (e.g. a hand edit); such conflicts are listed in the report instead.

### 3. Provenance on every value

- Sources are catalog entries (e.g. `source.inkarnate_map_v1`) with a name tag, a date and notes.
- Every imported value records its `source` id, and optionally a `confidence` (e.g. surveyed / estimated / guessed). Hand-entered values use a source id too.

### 4. Alignment before extraction

Any spatial source is first **aligned to the world km frame** (ADR-006 §1) using a scale and two or three control points. The alignment is stored with the source, so it is done only once.

## Initial importers

### Inkarnate map (`apps/saskan_grid/map_data/references/Saskan_map.jpg`, 3072 × 2304 px)

The image is painted art, not data, so it supports different uses with different reliability:

| Use | Method | Reliability |
|---|---|---|
| **Reference underlay** | Image shown under the grid in the inspector, with adjustable transparency, for hand authoring | High; highest value |
| **Land/water** | Mask by colour; `water_fraction` per L0 hex = share of water pixels. Thin rivers removed by a size filter | Good |
| **Elevation hint** | Lighter colours mean higher ground (per the author); used to guide control-point placement | Indicative only |
| Terrain types | Colour sampling, suggestions only | Low; review by hand |
| Settlements, borders, rivers | Traced by hand on the underlay, or as vector lines through a vector importer | By hand |

**Alignment:** the scale bar gives 250 km = 390 px (0.641 km/px; corrected in DD-010, see the amendment), so the image covers about 1,969 × 1,477 km. The image centre is the world origin (ADR-006 §1):

```text
x_km = (px - 1536) * 0.641
y_km = (1152 - py) * 0.641
```

Each L0 hex (40 km) spans about 62 px, enough for sampling at L0 only. Finer levels are authored or generated.

### Elevation control points

No elevation data exists yet; the author has a mental map. The simplest workable approach:

1. Hand-enter a few dozen **control points**: peaks, passes, valley floors, lake surfaces. Each has a position, `elevation_m` and a source.
2. Fill in between them by **inverse-distance weighting**. Sea tiles from the land/water mask are fixed at sea level, with optional `depth_m`.
3. Adjust by adding points, not by editing tiles one at a time.

A more elaborate method (e.g. using image lightness as a shaping term) is added only if this proves insufficient.

## Consequences

- **Positive**: The knowledge for each source lives in one place; imports can be repeated safely; every value is traceable.
- **Positive**: The underlay and control-point tools are useful for hand authoring as well as importing.
- **Negative**: Each new source type needs its own importer and tests.
- **Negative**: Bitmap extraction remains approximate; review by hand is part of the workflow.

## Amendment (20-Dec-2026): Where the alignment is stored; scale corrected (DD-010)

**Decision:**

- An image source's alignment is part of its **source entry**: an `image` table with `file` (relative to the map data root), `width_px`, `height_px`, `km_per_px` and `origin_px` (the pixel at the world origin). Datasets name the image drawn under them with `underlay` in `dataset.toml`. The underlay and the importers read the same entry.
- The Inkarnate map moved to `apps/saskan_grid/map_data/references/`, since the app reads it as data; the labelled PDF stays in `docs/references/`.
- The scale bar was re-measured at full resolution: its end ticks are 390 px apart (centres at columns 2592 and 2982), so **0.641 km/px**, not 0.643. The difference is about 3 km at the image edges.

**Reason:** ADR-007 §4 asks for the alignment to be stored with the source and done once; the earlier reading was taken by eye.

## Amendment (20-Dec-2026): Import settings and reports (DD-012)

**Decision:**

- An importer's settings live in `infrastructure/config/import_<name>.toml`, like other configuration (e.g. `import_land_water.toml`: water colour, mask filter sizes, surface thresholds).
- The import report (Markdown) and any review images go in the dataset's `imports/` folder and are committed with the data they describe.
- Importers write layer files in the hand-written style: records grouped by value, tiles sorted and wrapped, a header comment naming the import. The new files are reloaded through the normal loader before the import counts as done; if that fails the old files are restored.
- The land/water method is as above: water by colour, then a closing and an opening filter, then the water share per hex.

**Reason:** settings are tuned between runs and belong with the other configuration; reports are part of the review and travel with the data; readable files keep hand editing possible after an import.

## Amendment (22-Dec-2026): Ignore boxes, the geo underlay, polity areas (DD-018)

**Decision:**

- An image source may list **ignore boxes** (`ignore_px`): areas that are not geography, such as a scale bar. Every importer leaves those pixels out of a tile's count. The app still shows them.
- The underlay is the plain geographic map (`Saskan_geo_only_map.webp`, same canvas and alignment as `Saskan_map.jpg`). Images are read with Pillow, so WebP works in the app too.
- **Polity areas** come from a lands map drawn over the same canvas. Border lines are the pixels clearly darker than on the underlay. Areas are flood-filled over land from hand-placed seeds, stopping at lines, water, ignore boxes and a thin frame round the image. Each tile takes the majority area. Tiles under big labels take the polity all their neighbours share. The polity catalog stays hand-written.

**Reason:** comparing two aligned exports is more reliable than reading colours alone; seeds keep the author in charge of which area is which, and the report lists every uncertain tile for review.

## Amendment (22-Dec-2026): Feature names come from the AI agent

**Decision:** importers read geometry only: lines, areas, label positions. They never read label text (no OCR). For assisted import of feature names, the AI agent reads the labels from the map images, proposes catalog ids and glossary text, and the author confirms them. Maps meant for import are best exported twice on the same canvas, with and without labels: lines come from the clean version, label boxes from the difference between the two.

**Reason:** Inkarnate's decorative lettering is hard for OCR, and names become catalog ids that the author must own; an agent reading the image in a session is accurate and keeps a person in the loop.


## Amendment (22-Dec-2026): A narrower import refines a broader one (DD-019)

**Decision:** each border map (lands, regions, later provinces) has its own polity import settings. In the `polity` layer, a re-import still keeps other sources' records, with one exception. Where the imported polity lies within the held one by membership (a region within its land), and the held record has no time limits, the tile moves to the import. Equal values and held values that are already narrower are kept without a conflict. Anything else is still a conflict, listed as `held → imported`, which also checks that regions nest in their lands.

**Reason:** a region says everything its land says, and more. Without this rule, every region tile would conflict with the lands import. With it, the imports can run in any order and give the same values.
