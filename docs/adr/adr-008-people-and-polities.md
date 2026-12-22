# ADR-008: People and Polities on the Map

**Status:** Approved 18-Dec-2026

## Context

The map must show who holds which land and how many people live where, across a large rural population, many unnamed settlements, several sentient species (including undersea communities), nomadic groups, and borders that change over time. ADR-005 defines the general data model; this ADR applies it to political and demographic data.

### Scope boundary

This prototype is about **representing the Saskan Lands on a map**. Rich lore — relations between peoples, history, affiliations, causes of events, what each people calls the others — belongs to the separate lore-graph prototype. Here, catalogs stay **thin**: an id, a name tag, and only the attributes the map needs to draw or calculate. Ids are stable so that they can later be joined to lore-graph entities.

## Decision

> §1 and §5 are partly superseded by the 19-Dec-2026 amendment at the end: levels are land / region / province, tiles use the `polity` layer, and districts are added. The 22-Dec-2026 amendment adds zones and sea borders.

### 1. Polities: one catalog, three levels

| Level | Example | On the Saskan map |
|---|---|---|
| `sphere` | `sphere.saskantinon` (the Saskan Lands) | Frontier: heavy red/green/yellow/blue lines |
| `region` | `region.united_rider_provinces` | Thin solid lines |
| `province` | `province.oknott` | Dashed lines; often nation-like |

- A polity entry holds: `id`, `name` tag, `level`, `title` tag (e.g. `polity_title.dominion`, `polity_title.covenant`) and `boundary` (`firm` | `loose`). Specific terms like Dominion or Covenant are titles, not levels.
- **Membership** is a link record: child, parent, `valid_from`, `valid_to`. A province currently has one region, but several simultaneous links are allowed, so a change in the lore needs no structural change.
- ~~**Tiles reference only the province** (layer `province`).~~ Tiles reference the most specific polity known (layer `polity`; see the amendment). Region and ~~sphere~~ land are found by following membership links upward.
- **Non-Saskan lands** (Krunkinotto, Ilyushan, Aranzen, Komikol, …) are polities with no link to `sphere.saskantinon`. A little-known land can be a single entry with `boundary = "loose"`.
- **Unclaimed vs unknown**: `province = "none"` (reserved value) means known to be unclaimed (frontier, wilderness). No value means not yet authored.
- **Holding vs claiming**: membership links record who actually **holds** a province. The layer `claims` lists polities **asserting** a claim. Like any layer, `claims` can be set once for a whole province by a polity default (§5) rather than tile by tile.
- **Regions need not be contiguous**: a region is simply the set of provinces linked to it on a given day.
- **Borders are derived, never stored.** Province, region and frontier lines are drawn wherever the resolved polity changes between neighbouring tiles. `loose` polities are drawn with soft edges; tiles with claims can be drawn with hatching.

**Example: the Kahila Lands.** `region.kahila_lands` has three provinces: Kahilabeq, Kahilaqor (the Kahila Corridor) and Kahilakol. Kahilaqor is occupied by the Fatunik Dominion and the occupation is contested. In data:

| Record | Valid |
|---|---|
| Link `province.kahilaqor` → `region.kahila_lands` | until the occupation began |
| Link `province.kahilaqor` → `region.fatunik_dominion` | from the occupation onward |
| Default on `province.kahilaqor`: `claims = ["region.kahila_lands"]` | from the occupation onward |

On a current map the Kahila Lands are drawn as two separate pieces, with the Corridor inside the Fatunik Dominion and hatched as contested. The Kahila's decentralized social organization is lore; on the map it shows only through settlement patterns and, if wanted, `boundary = "loose"`.

### 2. Two habitats: land and marine

Undersea communities share coastal tiles with land peoples, so every people-related layer exists for both habitats:

| Land | Marine |
|---|---|
| `province` | `marine_province` |
| `rural_density` (people / km² of land) | `marine_density` (people / km² of water) |
| `settlement_pattern` | `marine_settlement_pattern` |
| `composition` | `marine_composition` |

Land area = hex area × (1 − `water_fraction`); water area = hex area × `water_fraction`. Settlements carry `habitat = "land" | "marine"`.

### 3. Where people live

- **Named settlements** are catalog entries: `id`, `name` tag, `class` (settlement-type ref), `habitat`, location (tile, or km position), and population records over time (§7).
- **Everyone else** is covered by `rural_density`, in people per km² of land (or water for marine).
- **Totals are derived, never stored**: rural people in a hex = density × area; total = rural + named settlements located in the hex.
- **Unnamed settlements are not modelled individually.** A settlement-type catalog (farmstead, hamlet, village, market town, collective, co-op, commune, nomadic camp, …) gives each type a typical size range. The layer `settlement_pattern` is a mix over those types, describing how the rural population lives.
- At finer zoom levels, seeded generation (ADR-006 §5) turns density and pattern into actual places.
- **Promotion**: naming a generated place turns it into a settlement entry, and its people move from the rural share into the settlement.

### 4. Who people are: population groups

- A **population group** is a thin catalog entry: `id`, `name` tag, and optional refs to species, culture, language and religion entries (themselves thin).
- Tiles and settlements store one mix over groups: `composition = {"group.a" = 0.6, "group.b" = 0.4}`.
- Totals by species, culture, language or religion are derived by summing over groups.
- Defining groups, and how they relate in the lore, is the author's call; the map only needs the ids and the mix.

### 5. Rules instead of per-tile entry

Population data is mostly written as **rules** and calculated, not entered tile by tile:

1. **Defaults by polity**: a value for any layer set on a region or province applies to its tiles. Precedence: tile override > province > region > sphere > global default.
2. **Terrain modifiers**: unitless multipliers by tile feature, e.g. river access × 2.5, coast × 1.5, mountains × 0.2, desert × 0.1.
3. **Overrides**: an explicit tile value wins over all rules.
4. **Seeded variation** (optional), so neighbouring tiles are not identical.

```toml
[[rules]]
scope = "region.settan_lands"
valid_from = 0
rural_density = 14            # people / km² of land
composition = { "group.a" = 0.5, "group.b" = 0.3, "group.c" = 0.2 }

[[modifiers]]
when = "river_access"
rural_density = 2.5           # multiplier
```

Rules carry validity intervals. Growth or contraction models are external tools that write new rules or snapshots for later days; they are not part of the data model.

### 6. Migrations

Nomadic and migratory groups (e.g. in Ny Lands and Arq) are **migration** catalog entries:

- `group` (population group), `people` (count)
- `route`: an ordered list of stops (tile or settlement), each with a stay in days
- `cycle_days`: the length of one full circuit; `start_day`: when the cycle is anchored

Position on day *N* is derived from `(N − start_day) mod cycle_days`, so no calendar rules are needed. Migrants are counted separately from `rural_density`, so nobody is counted twice.

### 7. Time

All polities, membership links, claims, rules, settlement populations and migrations carry `valid_from` / `valid_to` (ADR-005 §6). Population uses **snapshots**: a value holds until the next record. Smooth interpolation between snapshots can be added later without changing the data.

### 8. Combining across zoom levels

Extending ADR-005 §2: `rural_density` combines by land-area-weighted mean; `composition` and `settlement_pattern` combine **weighted by population**, not by area, so a sparse mountain hex does not count as much as a crowded valley.

### 9. Perspectives (deferred)

The base map is **canon**: the de facto situation as the author knows it. A **perspective** is a sparse overlay of political records tagged with a `viewpoint` id, holding only where that view differs from canon. Examples: viewpoint `region.fatunik_dominion` names `province.kahilaqor` as `name.south_juukol`; viewpoint `region.settan_lands` links `province.arq` to `region.settan_lands`.

- A map view is a day plus, optionally, one viewpoint. Each record resolves to the viewpoint's version if present, otherwise canon.
- Limits: political records and names only; one viewpoint at a time; viewpoint ids are thin polity or culture ids; no beliefs, confidence or reasons in map data.
- Overlays are produced by the lore-graph prototype and brought in through an importer (ADR-007). The map displays perspectives; it never reasons about them.
- Now: `viewpoint` is an optional field on membership links, claims and name records; absent means canon. Resolution logic and the importer come later.

## Out of scope (lore-graph prototype)

- Relations between polities (alliance, hostility, war) and their history
- Why a land is dangerous; a map-level `hazard` layer may be added later if the map needs to show it
- Modelling perception itself: who believes what and why. The map only displays the resulting overlays (§9)
- Detailed attributes of species, cultures, languages, religions and groups
- Demographic growth and contraction models (they plug in through §5)

## Consequences

- **Positive**: A few rules populate thousands of tiles; detail appears only where needed; no double counting.
- **Positive**: The same thin ids can later link the map to the lore graph.
- **Negative**: Calculated values must be traceable (which rule produced this number?) for authoring to be practical; the inspector must show this.
- **Negative**: Marine layers double the number of people-related layers.

## Resolved questions

- No regions currently lie outside Saskantinon; membership links would allow it later.
- The thin pink/red line marks the Kahila Lands region (example above).
- Ny Lands is a province of the Outer Lands. Arq is a region with a single province, Arq. That Arq is "sometimes considered part of the Settan Lands" is a matter of perception, kept in the lore graph.

## Amendment (19-Dec-2026): Lands, the `polity` layer, districts (DD-005)

**Context:** Implementing §1 showed three gaps. `sphere` suits Saskantinon but not the foreign lands, some of which (the Komikol Lands) have provinces of their own. "Tiles reference only the province" cannot express a land with no known subdivisions (Krunkinotto, Aranzen, Wesshewen, Ilyushan). And people recognize named areas, such as a town's hinterland or a historical or cultural area, that are not polities at all.

**Decision:**

- The levels are **`land` → `region` → `province`**. A land is this world's equivalent of a country; `land.saskantinon` replaces `sphere.saskantinon`. A polity id's first segment is its level. Regions exist only in the Saskan Lands for now.
- A province links to a region **or directly to a land** (`province.east_komikols` → `land.komikol`); a region links to a land. Links lie within the validity of both polities; the same pair may not overlap itself.
- The tile layer is **`polity`** (kind `ref`), holding the **most specific polity known**: usually a province, or a land with no known subdivisions. `"none"` still means known unclaimed. Higher levels come from membership links, as before. `marine_province` (§2) becomes `marine_polity` when people layers arrive.
- **Districts** are named areas outside the hierarchy, in their own catalog: `id` (`district.` prefix), names over time, `kind` (a free tag such as `district_kind.hinterland`), `official` (true / false), `boundary`, validity. The `districts` layer (kind `refs`, category `cultural`) lets a tile lie in several districts, which may cross polity borders.
- Polities and districts carry **names over time** (one or more name tags with validity, not overlapping) instead of a single `name`.
- **`viewpoint` (§9) is deferred**: no field is added until the lore-graph importer exists. The design of §9 is otherwise unchanged.
- Precedence in §5 reads: tile override > province > region > land > global default.

## Amendment (20-Dec-2026): How borders are derived and drawn (DD-007)

**Decision:**

- An edge between two tiles carries a border at the **highest level at which their resolved polities differ** (land, then region, then province), comparing the sets of polities at each level. Unclaimed tiles (`"none"`) have nothing at any level, so they meet any polity at a land border.
- Borders are drawn only between two tiles that **both have a `polity` value**. There is no political line along coasts or against unmapped tiles; coastlines are geography, derived from `surface`.
- A border is **loose** if the polity on either side at its level is `loose`; "soft edges" are drawn as the same line at lower opacity.
- Claimed tiles are **hatched** with one colour; who claims what is shown by the tile inspector.

## Amendment (22-Dec-2026): Zones, sea borders, lands beyond the map (DD-017)

**Context:** A clean map of Saskantinon and its neighbours shows named areas outside the lands that are not lands themselves (the Krunkinotto, Cushan Wilds, the Forgh, the Remarii Islands), and land borders that run through water in some places and stop at the coast in others.

**Decision:**

- A fourth polity level, **`zone`** (`zone.` prefix): a named area outside the lands. A zone stands alone; it is never a member of anything, and nothing is a member of it. The Krunkinotto is a zone, not a land (corrects the 19-Dec-2026 amendment).
- Border levels are checked in the order **land, zone, region, province**. A land beside a zone gives a land border; zone lines part zones from each other and from unclaimed tiles. A land border is loose if a land or zone on either side is loose.
- A **water tile may hold a polity**: territorial waters. **Open sea has no `polity` record**, so no line is drawn along the coast or across it. Open sea is never `"none"`, which would draw a border along every coast.
- A land may run past the dataset's edge; no border is drawn there.
- The display uses **one underlay**: the plain geographic map. Borders, labels and icons are drawn from the data; images of lands or labels are import sources.

