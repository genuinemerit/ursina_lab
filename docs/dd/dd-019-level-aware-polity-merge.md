# DD-019: Level-Aware Polity Merge and Per-Import Settings

**Status:** Done — 22-Dec-2026
**Type:** Feature - Infrastructure (importers, config), Data (scratch regions, testbed name fix)
**Branch:** `develop`
**Design:** ADR-007 (import tooling, provenance), ADR-008 and its DD-017 amendment (polity levels), DD-012 D7 (re-imports and conflicts), DD-018 D7–D8 (polity import)

---

## Overview

A new Inkarnate export, `Saskan_regions.webp`, shows the regions of Saskantinon and Komikol over the geographic map. It uses the same canvas as the other maps, with thick land lines, thin region lines and region labels. A trial run of the DD-018 importer on it worked without code changes:

- 10 regions were filled;
- the regions nest inside the imported lands on all but 4 tiles;
- the small island in the southern bay falls in Komikols Islands.

Two things stop it being used for real:

1. **One settings file.** `import_polities.toml` holds the lands map's source and seeds. A regions import needs its own source and seeds, and its own report, which must not overwrite the lands report.
2. **The merge.** DD-012 D7 keeps every record from another source and reports its tiles as conflicts. A regions import (`source.saskan_regions`) would therefore conflict with every tile the lands import (`source.saskan_lands`) filled, although `region.arq` on a tile says the same as `land.saskantinon`, and more.

This DD adds per-import settings and a merge that knows polity levels. It then sets up the regions in `scratch` and runs the import once the corrected map is in place.

## Decisions

### D1. Per-import settings

`saskan-import-polities` gains `--settings NAME`:

```bash
poetry run saskan-import-polities                                     # import_polities.toml (the lands)
poetry run saskan-import-polities --settings import_polities_regions  # the regions
```

- **Where the file is found:** a bare name is a file in `infrastructure/config/`, with `.toml` added if missing. A path containing `/` is used as given.
- **One schema:** every settings file uses the same schema (`import_polities.schema.json`) and needs a `#:schema` line.
- **Report names follow the file name.** Strip the `import_` prefix from the file's stem, then add `.md` for the report and `_preview.png` for the preview:

| Settings file | Report | Preview |
| --- | --- | --- |
| `import_polities.toml` | `polities.md` (unchanged) | `polities_preview.png` |
| `import_polities_regions.toml` | `polities_regions.md` | `polities_regions_preview.png` |

- The default file keeps its name, so the existing command, wrapper and report don't change.
- `saskan-import-land-water` keeps its single settings file; it gets no option.

### D2. The level-aware merge

These rules apply to the `polity` layer. **Held** means a tile's record from another source; **imported** means the value this import found for that tile. One polity lies **within** another when a chain of memberships leads from it up to the other: `region.arq` lies within `land.saskantinon`.

| The held value is… | Result | Reported as |
| --- | --- | --- |
| no record | the imported value is written (as now) | — |
| the same as the imported value | the held record stays | agrees |
| broader: the imported value lies within it, and the held record has no time limits | the tile **moves** to this import; the held record loses that tile | refined |
| narrower: it lies within the imported value | the held record stays | already more specific |
| anything else: an unrelated polity, `"none"`, or a held record with time limits | the held record stays | conflict (as now) |

- **Records with time limits are never edited.** These are history, so they keep their tiles, and the tile is reported as a conflict. Imports and ordinary hand edits make records without limits.
- **A record that loses its last tile is dropped.** The others are rewritten without the moved tiles, as the DD-012 writer already rewrites kept records.
- **The order of imports doesn't matter.**
  - Lands first, then regions: the region tiles move out of the lands records.
  - Regions first, then lands: those tiles are already more specific, so the lands import fills only the rest.
  - Re-running either import gives the same layer.
- **A shrinking import leaves gaps.** If a region import no longer covers a tile it held before, that tile is left with no record, because its land record gave it up. The report counts these tiles and says to re-run the broader import, which fills them.
- **Conflicts are the nesting check.** A region tile over the wrong land is a conflict that names both values. That is how the bay island and the 4 mismatched trial tiles would be listed.
- **Where the code lives:**
  - The generic `merge` (`importers/land_water.py`) gains an optional `judge(held, imported) -> Outcome`, where `Outcome` is one of keep, replace or conflict.
  - Without a judge, every held tile is a conflict, so `saskan-import-land-water` behaves exactly as before.
  - `Merged` gains `refined`, `agreed` and `narrower` tile lists beside `conflicts`.
  - A new pure function `within(catalog, polity_id, ancestor_id) -> bool` in `domain/services/politics.py` follows memberships, ignoring their dates (see question 2). The polity import builds its judge from it.

### D3. Report

The polity report gains these items:

- **The settings file used**, at the top.
- **"Refined"**: tiles moved from other sources, grouped as `held → imported`, with counts. The tile lists are ready to paste.
- **"Agrees"** and **"Already more specific"**: counts only. These tiles are not wrong.
- **"Conflicts"**: now grouped as `held → imported (source)`, with tile lists, so a nesting mismatch can be read at once.
- **"No longer covered"**: the count from D2, with the hint to re-run the broader import.

### D4. Regions in `scratch`

- **Image and source:**
  - Move `Saskan_regions.webp` from `docs/references/` to `map_data/references/`. Use the corrected map once it arrives; it replaces the trial copy.
  - Add `source.saskan_regions` to `scratch/sources.toml`, with the same alignment and `ignore_px` as the other maps, and a glossary name.
- **Catalog:** hand-written, as in DD-018 D6. All regions are firm.

| Region id | Member of |
| --- | --- |
| `region.covenant_of_varkaar`, `region.fatunik_dominion`, `region.weir_lands`, `region.eelan`, `region.settan_lands`, `region.outer_lands`, `region.arq` | `land.saskantinon` |
| `region.west_komikols`, `region.east_komikols`, `region.komikols_islands` | `land.komikol` |

- **Glossary names** follow the map: "Covenant of Varkaar", …, "West Komikols", "East Komikols" (the map's "Komilkols" was a typo, now fixed), "Komikols Islands".
- **Settings:** `import_polities_regions.toml`, with `source = "source.saskan_regions"` and the line settings from `import_polities.toml`.
  - In the trial, `darker_by` 20 and 30 gave the same result, so thin region lines need no separate threshold.
  - The seeds are the trial's: one per region, plus an island seed for Komikols Islands at about (1740, 1750) in the bay.
  - The other lands' and zones' seeds are copied too, so their areas come out as "agrees" rather than as unreached land (question 5).
  - On the corrected map, every seed is checked again; the importer names any seed that lands on a label or line.

### D5. Name correction: Komikols Islands

The earlier input was "Komikol Islands"; the correct name is **Komikols Islands**.

- In the testbed, `province.komikol_islands` becomes `province.komikols_islands`. Its glossary entry becomes "Komikols Islands", and the polity, membership and DD-005 table lines are updated to match.
- The testbed has no tiles for it, so no layer changes.
- See question 3 for West and East Komikol.

### D6. Running the import

Once the corrected map is in place:

1. Run `saskan-import-polities --settings import_polities_regions --dry-run`.
2. Review the report and preview. Expected: about 1,300 Saskantinon tiles and about 200 Komikol tiles refined to regions, the bay island refined from no record, and few or no conflicts.
3. Run it for real, then run the lands import again to confirm the layer doesn't change.
4. Check in the app: region borders show as thin lines inside the lands, and the inspector shows land and region.

## Changes

| Where | Change |
| --- | --- |
| `domain/services/politics.py` | `within` |
| `infrastructure/importers/land_water.py` | `merge` takes an optional judge; `Merged` gains `refined`, `agreed`, `narrower` |
| `infrastructure/importers/run_polities.py`, `polity_report.py`, `files.py` | `--settings`, report names from the file stem, polity judge, new report sections |
| `infrastructure/config/import_config.py` | `load_polity_settings` takes a name or path |
| `infrastructure/config/import_polities_regions.toml` | New settings (D4) |
| `map_data/references/`, `scratch/sources.toml`, `scratch/polities.toml`, `scratch/layers/polity.toml`, `scratch/imports/` | Regions image, source, catalog, imported layer, reports |
| `testbed/polities.toml`, `glossary/en.toml` | Komikols Islands (D5); region names |
| Tests | `within`; every row of the D2 table, including time-limited and emptied records; land/water merge unchanged; the settings option and report names; a synthetic lands-then-regions run and the reverse order giving the same layer |
| Docs | Data guide (§3.5 several polity imports and the merge rules, commands, report sections); ADR-007 amendment (a narrower import refines a broader one); roadmap; `CLAUDE.md`; `docs/README.md`; DD-005 table |

## Out of scope

- **Provinces:** the same mechanism will apply when a provinces map exists.
- **Districts:** they overlap and go in another layer.
- **Suggested memberships from overlap, label-box detection, seed suggestions, nearest-area fill for islands, a preview with names:** these stay on the roadmap's Later list as import refinements.
- **Dated memberships in `within`.**

## Outcome

Implemented as decided, with the recommended answers. Changes made while running it on the corrected regions map:

- **Seeds.** On the corrected map the "Komikols Islands" label moved onto one island seed, and it cuts the island's north into small fragments. One seed point was dropped. A seed box over the label, inside the region's thin lines, takes the fragments.
- **Report.** A "kept from other sources" row is added to the tile table, so "no record" counts only open sea. "Land no seed reached" now says that a record the tile already has is kept.
- **Layer file.** Records are sorted by source, then value, under a header that names no single source. The file comes out byte-identical whichever import ran last.
- **Provenance.** In either order the values are identical. Tiles both maps agree on (other lands and zones) keep the source that wrote them first. Run lands first, then regions, and they stay with `source.saskan_lands`.
- **Testbed.** West and East Komikol were renamed too, to West and East Komikols (question 3), in the data, glossary, tests, DD-005, DD-007 and ADR-008. The README's duplicate ADR-007 line was merged.

Results on `scratch` (regions import after the lands import):

| Region | Tiles |
| --- | ---: |
| Fatunik Dominion | 538 |
| Settan Lands | 228 |
| Outer Lands | 213 |
| Covenant of Varkaar | 170 |
| West Komikols | 116 |
| Arq | 65 |
| East Komikols | 63 |
| Weir Lands | 59 |
| Eelan | 36 |
| Komikols Islands | 20 (the bay island included) |

- **Merge results:** 1,504 tiles refined from `source.saskan_lands`; 356 agree (other lands and zones); 0 conflicts; 0 unreached.
- **Label tiles:** 2 were filled from their neighbours.
- **To review:** 67 border tiles fall below purity 0.7.
- **Re-runs:** re-running the lands import changes nothing.
- **Left for the author:** tile `[2, 11]`, a mostly-sea tile at the edge of the Komikols Islands label. The lands map gives it to Komikol, but it has too little region area for a region, so it keeps `land.komikol`.

Checks: 754 tests passed, with 100% coverage of the importer modules, `politics.py` and `import_config.py`; mypy and pylint (10.00), black and isort are clean; doctests pass; `saskan-check-data` is OK for both datasets. The app shows the region borders inside the land borders, and the inspector shows land and region.

## Open questions (answered)

1. **Refine hand records too?** The D2 rule moves a tile out of any record without time limits, including hand edits (`source.scratch`). A hand-entered `land.komikol` refined to `region.komikols_islands` keeps its meaning, since the region implies the land. *Recommend yes.* The alternative is to refine only records from other import sources, which would make every hand-entered land a permanent conflict.
2. **Ignore membership dates in `within`?** No scratch membership has dates, and imported records have none either. *Recommend ignoring dates for now*; revisit with dated memberships.
3. **West and East Komikol in the testbed:** the regions map says "West Komikols" and "East Komikols". *Recommend renaming them* (`province.west_komikols`, "West Komikols", and the same for east) to match the map and Komikols Islands. That would also touch an inspector test and DD-007 table text.
4. **Settings as separate files** (D1), or one file with named `[imports.regions]` tables? *Recommend separate files*: the schema and loader stay as they are, and each file reads alone.
5. **Seed the other lands and zones in the regions settings?** *Recommend yes*: their tiles come out as "agrees", the report stays clean, and the regions map's own copy of those borders is checked against the lands map's.
