# DD-017: Zones, Sea Borders and the One-Underlay Rule

**Status:** Done — 22-Dec-2026
**Type:** Feature - Domain (polity levels, borders), Presentation (border style, inspector); Docs
**Branch:** `develop`
**Design:** ADR-008 §1 and its amendments (DD-005, DD-007), DD-010 (underlay), DD-012 (importers); review of `docs/references/Saskantinon and neighbors.png`, 22-Dec-2026

---

## Overview

A clean Inkarnate layer showing Saskantinon and its neighbours revealed four things the model and docs should settle **before** the first polity import:

1. **Zones.** Some named areas outside Saskantinon do not rise to the level of a land: the Krunkinotto, Cushan Wilds, the Forgh, the Remarii Islands. Today a tile can only be in a land, region or province, or be `"none"` (known unclaimed). A district could name such an area but gets no border, and nothing says it is outside the lands.
2. **Sea borders.** Some land borders run through water, and others stop at the coast. The model never says whether water tiles may hold a polity.
3. **Lands beyond the map.** Wesshewen, Ilyushan, Aranzen and the Komikols continue past the image edge.
4. **Underlays.** The app shows **one** underlay: the plain geographic map, with no lines, labels or icons. Borders, labels and icons are drawn from the data. Images such as the lands map are **import sources**, not display layers.

Items 2 to 4 need no code. Item 1 is a small domain change.

## Decisions

### D1. A fourth polity level, `zone`

- `PolityLevel.ZONE = "zone"`; ids start with `zone.` (e.g. `zone.cushan_wilds`); the schema allows `"zone"` in `level` and the id pattern.
- A zone stands alone: it is never a member of anything and nothing is a member of it (`ALLOWED_PARENTS[ZONE] = ()`; no level lists `ZONE` as a parent). `boundary` stays required; zones will usually be `loose`.
- The `polity` layer may name a zone as a tile's polity, like any other polity.
- `"none"` keeps its meaning: known unclaimed, in no land and no zone.

### D2. Zone borders

Border levels are checked in this order: **land, zone, region, province**. The first level whose polities differ sets the border.

| Tiles on each side | Border |
| --- | --- |
| Saskantinon / Cushan Wilds | land (the lands differ: Saskantinon versus nothing) |
| Cushan Wilds / the Forgh | zone |
| Cushan Wilds / `"none"` | zone |
| Saskantinon / Komikols | land, as today |

This matches the lands map: lines between a land and a zone are drawn like land lines, while zones are set apart from each other and from unclaimed tiles by a lighter line.

A border is loose if a polity on either side at its level is loose. For a **land** border, a zone on either side counts too, so Komikol (firm) beside the Krunkinotto (loose) gives a loose land line.

- `display.toml` gains a required `[borders.zone]` line (default: dark grey, 2 px, dashed 3 km / 3 km). The display schema and `BorderSettings` gain `zone`.
- Draw order becomes province, region, zone, land (loose before firm at each level).

### D3. Inspector

A zone tile shows **only** its zone row (land, region and province would all be empty). Every other tile shows land, region and province as before, with no zone row. Glossary: `polity_level.zone = "Zone"`.

### D4. Water tiles and sea borders (docs only)

The code already works this way; the data guide and ADR-008 now say so:

- A water tile **may** hold a `polity` value: territorial waters. Edges between it and tiles of the same polity carry no border.
- Open sea has **no** `polity` record, so no border is drawn along the coast or across it.
- Do **not** mark open sea `"none"`. `"none"` is a value, so a border is drawn between it and every land tile.

### D5. Lands beyond the map (docs only)

A land may run past the dataset's edge. Its tiles end at the edge, and no border is drawn there (unmapped tiles carry none). One line in the data guide.

### D6. One underlay (roadmap and docs)

- The display shows one underlay: the plain geographic map. When the pristine geo map arrives it replaces `Saskan_map.jpg` as the `source.saskan_map` image. It is the same canvas, so the alignment stays.
- Per-category or several underlays are dropped from the Later list ("several underlays" under Display extras).
- Category images (lands, regions, labels) are import sources. They may later be shown as a temporary trace overlay while editing, which is not designed here.

### D7. Roadmap entries (no design)

- **Polity border import** from a clean lands layer: border lines found by colour, flood fill over land with the DD-012 water mask as a barrier, a seed table (polity id → pixel) in the importer's TOML, majority of land pixels per L0 tile, and a report and preview listing low-purity tiles. Export tips: one clean layer per political level, labels hidden, a border colour used nowhere else.
- **Map labels from data:** label text tags and anchor points, which importers may help collect; placement by zoom with collision; rendering in Ursina.
- **Map icons from data:** own symbols or generated marks, never Inkarnate's.

### D8. Checked, no change

- **Texture size:** Ursina sets `textures-auto-power-2`, which pads non-power-of-two images only where the graphics card cannot draw them. The 3072 × 2304 underlay is drawn at full size.
- **The 11 MB PNG** stays untracked. Import sources go in `map_data/references/` with plain names (e.g. `saskan_lands_borders.png`) when the repaired map arrives.

## Changes

| Where | Change |
| --- | --- |
| `domain/models/polity.py` | `ZONE`, `ALLOWED_PARENTS` entry, docstrings |
| `domain/services/politics.py` | `_RANK[ZONE] = 2`, the same as land, so no lookup climbs from a land to a zone or back |
| `domain/services/borders.py` | `LEVELS_DOWN = (LAND, ZONE, REGION, PROVINCE)`; module docstring |
| `data/schemas/polities.schema.json` | `zone` in `level` and in the id pattern |
| `presentation/style.py`, `frame.py` | `BorderSettings.zone`; draw order; style lookup |
| `presentation/inspector_content.py` | Zone row only when set |
| `infrastructure/config/display.toml`, `display.schema.json`, `display_config.py` | `[borders.zone]` |
| `map_data/glossary/en.toml` | `polity_level.zone` |
| `map_data/testbed/` | `land.krunkinotto` becomes `zone.krunkinotto` (loose), as the lands map shows it (question 3); glossary keys follow |
| Tests | Polity model (zone has no parents, cannot be a parent), politics (`polity_at` per level on a zone tile), borders (the table in D2), inspector (zone row shown or hidden), display config, testbed counts |
| Docs | ADR-008 amendment; data guide §4.3 (zone, territorial waters, open sea, lands beyond the edge) and §3.4 (one underlay); roadmap (D6, D7, DD-017); `CLAUDE.md`; `docs/README.md` |

## Out of scope

The polity border importer, map labels, icons and a trace overlay: these are on the roadmap (D7). The `scratch` dataset gets no polity data yet.

## Outcome

- Implemented as decided. The answers to the open questions: `zone`, the dashed zone line, and the Krunkinotto is a zone, not a land (`zone.krunkinotto`, shown as "The Krunkinotto").
- Two refinements were made during implementation:
  - **Looseness:** a loose zone softens a land border (D2). The test bed's Komikol–Krunkinotto line stays loose, as before.
  - **Inspector:** on a zone tile, only the zone row is shown (D3).
- The unit tests of `polity_at` keep a "land with no known subdivisions" case, using `land.wesshewen`.
- Checks: 677 tests passed, with 100% coverage of the changed pure modules; mypy and pylint (10.00), black and isort are clean; `saskan-check-data --dataset testbed` is OK; the app starts on the test bed.

## Open questions (answered)

1. **Name of the level:** `zone`? Alternatives: `area`, `wilds`, `march`. *Recommend `zone`*: it is neutral, and it is the word you used.
2. **Zone–zone line:** a lighter dashed line (D2)? Or no line at all between zones? *Recommend the dashed line*: without it, the Forgh and Cushan Wilds would read as one area.
3. **The Krunkinotto:** the testbed has `land.krunkinotto` ("a land with no known subdivisions"), but the lands map labels it in the small type of a zone. *Recommend* making it `zone.krunkinotto` in the testbed. That also gives the tests their zone, with no invented data. If it really is a land, the testbed gets a placeholder zone (`zone.test_wilds`) on its two `"none"` tiles instead.
