# DD-005: Polities, Districts & Political Layers

**Status:** Done — 19-Dec-2026
**Type:** Feature - Domain, Data
**Branch:** `develop`
**Design:** ADR-008 §1 and §7, ADR-005 §1–2 and §5–6; amends ADR-008 (lands, the `polity` layer, districts, viewpoint deferred)

---

## Overview

Add who holds the land, the named areas people recognize, and when:

- a **polity catalog** with three levels, **land → region → province**, names over time, and time-limited **membership links**;
- a **district catalog** for named areas that sit outside that hierarchy: a town's hinterland, a recognized cultural or historical area, official or not;
- the **`ref` and `refs`** value kinds, so layers can point at catalog entries, and a new **`cultural`** category;
- three layers: **`polity`** (who holds a tile), **`claims`** (who asserts a claim) and **`districts`**;
- queries: "which polity holds this tile on day N, at each level" and "which districts is it in";
- the Kahila example (ADR-008 §1), two foreign lands and two districts in the test bed.

Nothing is rendered; borders are derived later (DD-006 onwards).

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | Polity levels are **`land`**, `region`, `province`; a polity id's prefix is its level (`land.saskantinon`, `region.kahila_lands`, `province.kahilaqor`) | A land is this world's equivalent of a country: the Saskan Lands, the Komikol Lands, Krunkinotto. Replaces ADR-008's `sphere`. |
| D2 | Memberships: a **province links to a region or a land**; a **region links to a land**. Several links may hold at once; the same pair may not overlap itself | Regions exist only in the Saskan Lands for now; the Komikol Lands go straight from land to province. |
| D3 | The tile layer is **`polity`**: the most specific polity known for the tile. Usually a province; a land with no known subdivisions (Krunkinotto, Aranzen, Wesshewen, Ilyushan) is referenced directly. `"none"` means known unclaimed | Replaces ADR-008's "tiles reference only `province`", which cannot express a land without provinces. |
| D4 | **Districts are not a polity level.** They have their own catalog and a `refs` layer, so a tile can be in several at once | A hinterland and a cultural area can overlap, cross province or region borders, and exist without official status. |
| D5 | A district holds `id` (`district.` prefix), `names` over time, `kind` (a free tag such as `district_kind.hinterland`), `official` (true / false), `boundary` (`firm` / `loose`) and optional validity. No link to a town yet | Thin, as ADR-008 asks. A free-tag `kind` needs no code change for new kinds. A `centre` field can point at a settlement once settlements exist. |
| D6 | New layer category **`cultural`**, used by `districts` | Districts mix economic, historical and cultural areas; "cultural" is the best single label. |
| D7 | A `ref` / `refs` layer declares its **`catalog`** (`polities` or `districts`). `ref` aggregates by `mode`; `refs` by **`union`**. `refs` values are lists of unique ids; an empty list means "none" | ADR-005 §2 has no rule for lists; union keeps every claim or district when levels combine. |
| D8 | **Containment**: a membership link, or a layer record pointing at a polity or district, must lie within that entry's validity | Catches records that outlive or predate what they name. |
| D9 | **`viewpoint` is deferred** until the lore-graph importer exists | Nothing would read it yet, and it would complicate overlap rules. ADR-008 §9 is amended. |
| D10 | Polities and memberships share **`polities.toml`**; districts are in **`districts.toml`**. Both files are optional | Small, read together; a dataset without politics needs neither. |
| D11 | Polity defaults and rules (ADR-008 §5) remain deferred, so the test bed writes `claims` tile by tile | As DD-004 D1. |

## Data files

`polities.toml`:

```toml
#:schema ../../src/saskan_grid/data/schemas/polities.schema.json

[[polities]]
id = "land.saskantinon"
level = "land"
boundary = "firm"
names = [{ name = "land.saskantinon.name" }]

[[polities]]
id = "region.fatunik_dominion"
level = "region"
title = "polity_title.dominion"
boundary = "firm"
names = [{ name = "region.fatunik_dominion.name" }]

[[polities]]
id = "province.kahilaqor"
level = "province"
boundary = "firm"
names = [{ name = "province.kahilaqor.name" }]

[[memberships]]
child = "province.kahilaqor"
parent = "region.kahila_lands"
valid_to = 1000              # until the occupation

[[memberships]]
child = "province.kahilaqor"
parent = "region.fatunik_dominion"
valid_from = 1000
```

A polity holds `id`, `level`, `names` (one or more `{ name, valid_from?, valid_to? }`, not overlapping), `boundary`, optional `title` tag, optional `valid_from` / `valid_to`.

`districts.toml`:

```toml
#:schema ../../src/saskan_grid/data/schemas/districts.schema.json

[[districts]]
id = "district.test_hinterland"
kind = "district_kind.hinterland"
official = false
boundary = "loose"
names = [{ name = "district.test_hinterland.name" }]
```

Registry additions:

```toml
[layers.polity]
category = "political"
kind = "ref"
catalog = "polities"
aggregate = "mode"

[layers.claims]
category = "political"
kind = "refs"
catalog = "polities"
aggregate = "union"

[layers.districts]
category = "cultural"
kind = "refs"
catalog = "districts"
aggregate = "union"
```

Layer files keep their DD-004 shape; values are an id (`"province.kahilaqor"`, `"none"`) or a list of ids (`["region.kahila_lands"]`).

## Checks

| Check | Where |
| --- | --- |
| Polity id is a tag whose prefix matches `level`; district id has the `district.` prefix; `kind` and `title` are tags; ids unique within each catalog | domain, loader |
| Each polity and district has at least one name; names do not overlap in time | domain |
| Membership: child and parent exist; parent is a higher level (province → region or land; region → land); the link lies within both entries' validity; the same pair does not overlap | domain (`PolityCatalog`) |
| `ref` value is a tag or `"none"`; `refs` value is a list of unique tags | domain (`LayerDef.check_value`) |
| `ref` / `refs` layers declare `catalog`; other kinds do not; aggregates match the kind | schema, domain (`LayerDef`) |
| Every referenced id exists in the layer's catalog | loader |
| A record lies within the validity of every entry it references (D8) | loader |

## Domain models and queries

| Module | Contents |
| --- | --- |
| `domain/models/registry.py` | `ValueKind.REF`, `REFS`; `Aggregate.UNION`; `Category.CULTURAL`; `LayerDef.catalog`; `LayerValue = float \| str \| tuple[str, ...]` |
| `domain/models/names.py` | `NameRecord(name, validity)`; `check_names(names)` (at least one, no overlaps) |
| `domain/models/polity.py` | `PolityLevel` (`LAND`, `REGION`, `PROVINCE`), `Boundary` (`FIRM`, `LOOSE`); `Polity(id, level, names, boundary, title=None, validity=ALWAYS)`; `Membership(child, parent, validity)`; `PolityCatalog(polities, memberships)` |
| `domain/models/district.py` | `District(id, names, kind, official, boundary, validity=ALWAYS)` |
| `domain/models/dataset.py` | `Dataset.polities: PolityCatalog`, `Dataset.districts: Mapping[str, District]` (empty when the file is absent) |
| `domain/services/politics.py` | `name_on_day(entry, day) -> Tag \| None`; `parents_on_day(catalog, polity_id, day) -> tuple[str, ...]`; `polity_at(dataset, tile, level, day) -> tuple[str, ...] \| None`; `districts_at(dataset, tile, day) -> tuple[str, ...]` |

`polity_at` reads the tile's `polity` value for that day and follows memberships upward to the requested level:

- `None`: no `polity` record for the tile that day (not authored);
- `()`: the tile is `"none"`; or nothing at that level holds it (a Komikol province has no region; a Krunkinotto tile has no province);
- otherwise the sorted ids at that level, usually one.

## Test bed

Political layers over the existing 144 hexes. Names marked *test* are placeholders, not lore, and are noted as such in the data.

| Entry | Level / kind | Where | Notes |
| --- | --- | --- | --- |
| `land.saskantinon` | land | north and centre, via its regions | |
| `region.kahila_lands` | region, `loose` | Kahilabeq, Kahilakol; Kahilaqor until day 1000 | |
| `province.kahilabeq`, `province.kahilakol` | province | north-centre, centre | |
| `province.kahilaqor` | province | a narrow strip between them | in Fatunik Dominion from day 1000; claims `["region.kahila_lands"]` from day 1000 |
| `region.fatunik_dominion` | region, title `dominion` | its own province in the east; Kahilaqor from day 1000 | |
| `province.test_fatunik` | province (*test*) | east, inland of the coast | its name changes on day 500, for `name_on_day` |
| `land.komikol` | land | the south | |
| `province.east_komikols`, `province.west_komikols` | province, directly in the land | the south | |
| `province.komikols_islands` | province | no tiles (the test bed has no islands) | |
| `land.krunkinotto` | land, `loose`, no subdivisions | the south-east desert | tiles point at the land (now `zone.krunkinotto`, DD-017) |
| `"none"` | | the western mountains | known unclaimed |
| `district.test_hinterland` | `district_kind.hinterland` (*test*) | a ring of tiles inside Kahilabeq | `official = false` |
| `district.test_cultural` | `district_kind.cultural` (*test*) | across the Kahilabeq–Kahilaqor border | overlaps the hinterland on one tile |

Sea tiles have no `polity` record; the lake belongs to the province around it.

Known answers for tests:

- A Kahilaqor tile: region `region.kahila_lands` on day 999 and `region.fatunik_dominion` on day 1000; land `land.saskantinon` on both days.
- A Komikol tile: province `province.east_komikols`, region `()`, land `land.komikol`.
- A Krunkinotto tile: province `()`, land `land.krunkinotto`.
- A mountain tile gives `()` at every level; a sea tile gives `None`.
- The overlap tile is in both districts.

## Tasks

- [x] Registry, schema and `LayerDef`: `ref` / `refs`, `catalog`, `union`, `cultural`.
- [x] Domain: `names.py`, `polity.py`, `district.py`; `Dataset.polities` and `Dataset.districts`.
- [x] Schemas `polities.schema.json` and `districts.schema.json`; the loader reads both files (optional) and resolves references.
- [x] `domain/services/politics.py`.
- [x] Test bed: `polities.toml`, `districts.toml`, `layers/polity.toml`, `layers/claims.toml`, `layers/districts.toml`; registry entries.
- [x] Tests: models and catalog checks; each loader check with a broken fixture; queries; the test bed's known answers.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of new and changed modules.
- [x] ADR-008 amendment: levels land → region → province; provinces may link directly to a land; the `polity` tile layer; districts; `viewpoint` deferred. ADR-005: `cultural` category.
- [x] Docs: roadmap, CLAUDE.md, READMEs; this document → Done with an outcome section.

## Out of scope

- Border drawing and hatching for claims (rendering, DD-006 onwards)
- Polity defaults and rules (ADR-008 §5); `marine_province` and people layers
- `viewpoint` overlays (D9); relations between polities (lore graph)
- Linking districts to settlements (no settlement catalog yet)

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- The test bed loads through `app.toml`, and the known answers above hold.
- Breaking any rule in the Checks table in a TOML file gives a clear error naming the file.

## Outcome

- 323 tests pass (220 before, 103 new); 100% coverage of every module except the Ursina entry point. black, mypy (strict) and pylint (10.00) clean.
- The test bed now holds 12 polities, 10 membership links and 2 districts, and 7 layers. 132 land tiles have a `polity` record: 24 `"none"` (western mountains), Kahilabeq 27, Kahilaqor 9, Kahilakol 18, the test Fatunik province 22, Krunkinotto 14, West and East Komikols 9 each. The 12 sea tiles have none. Every known answer above holds.
- The new layer files were generated once by a throwaway script, as in DD-004; from now on they are hand-edited data.

Changes from the draft, all small:

- `Validity.within(other)` was added for the containment checks (D8).
- `NONE = "none"` is a named constant in `registry.py`; a `refs` list may not contain it (an empty list means none).
- `PolityCatalog.parents_of(id)` returns a polity's links; `ALLOWED_PARENTS` in `polity.py` holds the level rules.
- `value_on_day(layer, tile, day)` was added to `domain/services/politics.py` for single-tile lookups.
- The new catalog files have no `notes` fields; placeholders are marked with TOML comments.
- `pyproject.toml` sets pylint's `max-attributes` to 8: `LayerDef`, a plain frozen record, now has eight fields.
- The `HexCoord` doctest example now shows its `ValueError`, so `pytest --doctest-modules` passes.
