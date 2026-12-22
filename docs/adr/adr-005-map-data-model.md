# ADR-005: Map Data Model — Layers, Catalogs, Places, Time

**Status:** Approved 18-Dec-2026

## Context

The hex grid carries mapped game information: geographic (including elevation), political, demographic and cultural. Data is typed in by hand or imported from existing sources (ADR-007). It changes over time, must support localization, and will eventually exist at several zoom levels (ADR-006). ADR-002 and ADR-004 assumed a per-tile `properties` dict; that does not scale to these needs.

Scope: this prototype represents the Saskan Lands **on a map**. Relationship-heavy lore belongs to a separate lore-graph prototype, so catalogs here stay thin (see ADR-008).

## Decision

### 1. Layers and catalogs

- A **layer** is one property over one grid level, e.g. `elevation_m` or `province`. A tile's "properties" are whatever each layer holds at its coordinate. Layers can be dense (a value on every tile) or sparse (values on some tiles), and the presentation layer can show or hide them.
- A **catalog** holds named entities: polities, settlements, settlement types, population groups, migrations, water bodies, rivers, roads. Entries have a stable id (`province.oknott`), a name tag (§5), and only the attributes the map needs. Hierarchies (province → region → land) use time-limited membership links (ADR-008).
- Layers refer to catalog entries by id; they never copy entity data.

Each layer value has one of five kinds:

| Kind | Meaning | Example |
|---|---|---|
| `num` | Number with a unit | `elevation_m = 1240` |
| `enum` | One of a declared set of values | `landform = "hills"` |
| `ref` | Id of a catalog entry | `province = "province.oknott"` |
| `refs` | List of catalog ids | `claims = ["region.kahila_lands"]` |
| `dist` | Shares of catalog entries, summing to 1 | `composition = {"group.a" = 0.7, "group.b" = 0.3}` |

### 2. Real units only

Every quantity is stored in real units: m, km, km², people, km/day, or a unitless fraction (0–1). **No per-hex quantities** such as "movement points per hex", "population level 3" or "hexes from the capital". Test for any property: *would the value mean the same thing if the hex size changed?* Grid-based figures may be displayed, but they are calculated, never stored.

Each property also declares how it combines across zoom levels (ADR-006), even while only one level exists:

| Property type | Examples | Child → parent |
|---|---|---|
| Extensive (grows with area) | `cultivated_km2`; derived population totals | sum |
| Intensive (independent of area) | `elevation_m`, `forest_fraction`, `rural_density` | area-weighted mean |
| Categorical | `landform`, `province` | most common value |
| Distribution | `composition`, `settlement_pattern` | population-weighted combination (ADR-008 §8) |

### 3. Places: tiles, edges, corners

Data can attach to three kinds of place:

- **Tiles**: hexes, addressed by `HexCoord`.
- **Edges**: the side shared by two hexes. **Each hex owns its N, NE and SE edges**; an edge is addressed `(hex, direction)`. A hex's S, SW and NW edges are owned by its S, SW and NW neighbours.
- **Corners**: the point where three hexes meet. **Each hex owns its E and W corners**; a corner is addressed `(hex, "E" | "W")`. In a flat-top grid every corner is the E or W corner of exactly one hex.

Every edge and corner therefore has exactly one address.

### 4. Area, line and point features

How a feature is represented depends on its size **relative to the hex size at that level**:

| Feature size | Representation | Examples at L0 (40 km hexes) |
|---|---|---|
| Covers several hexes | **Area**: tile layers | sea, inland sea, large lake |
| Long and narrow | **Line**: a network of segments | river, road, canal |
| Smaller than a hex | **Point**: feature inside a tile, or on an edge or corner | small lake, settlement, bridge, ford |

- **Rivers run along edges.** A river segment is one edge. Its attributes are `class` (stream / river / major / navigable), flow direction (from corner to corner), and optional `width_m` and `flow`. Rivers join at corners. Tiles on both sides of a river edge have river access.
- **Roads run through tiles.** Each tile stores which of its six sides a road crosses, as six flags. Segment attributes are `class` (track / cart road / highway) and `condition`. Where a road crosses a river edge, a bridge or ford is a point feature on that edge.
- **Water bodies** are catalog entries (type: ocean / sea / lake / lagoon; salt or fresh; surface elevation). The tile layers are `surface` (land / water / mixed), `water_body` (a ref) and `water_fraction` (0–1). Lakes smaller than a hex are point features.
- **Coastlines are derived, never stored**: a shore edge is any edge between a land tile and a water tile.
- **Width is an attribute**, never geometry. The renderer draws each class at an exaggerated width.
- **Drawn shape is derived, never stored.** Curves are built from the connections and smoothed, with meander from a seed based on the coordinates, so the result is identical on every run. An importer may optionally keep shape hints (ADR-007).

Named rivers, roads and water bodies are catalog entries made up of segments or tiles, so they remain the same entity at every zoom level.

### 5. Text is always an i18n tag

Data never stores display text. Text fields hold **tags**: dotted, lowercase ASCII keys such as `settlement.byenung.name` or `landform.hills`. Translation tables, which map a locale and tag to a Unicode string, live outside the map data (see the 20-Dec-2026 amendment: the glossary). Enum values double as tag suffixes. A name can change over time: an entry's `name` is a list of tag records with validity intervals (§6), so a map of day *N* shows the name used then.

### 6. Time

- Time is an **integer day count** from the game world's zero date, as defined by the separate time-management application. There are no units smaller than a day.
- Every layer value, segment and catalog entry may carry `valid_from` (inclusive) and `valid_to` (exclusive). A missing value means unbounded in that direction.
- "The map on day *N*" means keeping the records where `valid_from ≤ N < valid_to`. A changed value is stored as a new record, not by editing the old one.

### 7. Property registry

Layers, their kind, unit, range, allowed values, combining rule and catalog are declared in a hand-written **TOML registry**, which is checked by a JSON Schema (see the ADR-004 amendment). Example:

```toml
#:schema ./registry.schema.json
[layers.elevation_m]
category = "geographic"
kind = "num"
unit = "m"
range = [-500, 9000]
aggregate = "mean"

[layers.polity]
category = "political"
kind = "ref"
catalog = "polities"
aggregate = "mode"
```

## Initial properties

| Category | Layers and catalogs |
|---|---|
| Geographic | `elevation_m`, `relief_m`, `landform`, `biome`, `surface`, `water_body`, `water_fraction`, `depth_m`; river network; water-body catalog |
| Political | `polity`, `claims`; polity catalog with land / region / province levels and zones (ADR-008) |
| People | `rural_density`, `settlement_pattern`, `composition`, with marine counterparts; settlement, population-group and migration catalogs (ADR-008) |
| Transport | road network |
| Cultural | `districts`; district catalog (ADR-008 amendment) |

Further properties (climate, soil, resources) are added to the registry as needed. No code change is required for that.

## Consequences

- **Positive**: Adding a property is a registry edit. The same data model works at every zoom level. Localization and history are built in rather than retrofitted.
- **Positive**: Game logic uses only stored connections, so rendering can improve without touching data.
- **Negative**: More concepts up front (layers, catalogs, places, validity intervals) than a per-tile dict.
- **Negative**: Edge and corner addressing needs careful tests for the ownership rules.

## Resolved questions

- Political hierarchy: Land (e.g. Saskantinon) → Region → Province (amended from "sphere" by the ADR-008 amendment), matching the map's heavy, thin solid and dashed lines (ADR-008 §1).
- Settlement population is a settlement catalog attribute; tiles hold only rural density; totals are derived (ADR-008 §3).

## Amendment (19-Dec-2026): `ref` and `refs` kinds, `cultural` category (DD-005)

**Decision:**

- Layer kinds are `num`, `enum`, `ref` (one catalog id, or `"none"`) and `refs` (a list of unique catalog ids). `ref` and `refs` layers declare their `catalog`; other kinds do not.
- `ref` combines by `mode`; `refs` combines by **`union`**, so every claim or district survives when levels combine (§2).
- A record that references a catalog entry lies within that entry's validity (§6).
- New category **`cultural`**, for named areas people recognize (districts, ADR-008 amendment).

## Amendment (20-Dec-2026): Display text lives in a glossary (DD-006)

**Decision:**

- Display text for each language is a **glossary**: `map_data/glossary/<language>.toml`, shared by all datasets, with the language set in `app.toml`. Keys are the tags themselves, written as TOML tables and dotted keys (`[landform]` / `hills = "Hills"` is the tag `landform.hills`), and the file is checked against a JSON Schema.
- Everything shown on screen comes from the glossary, including labels for things that are not catalog entries: `layer.<name>.name`, `category.<name>`, `unit.<name>`, enum values as `<layer>.<value>`, and `ui.*` for interface text. Texts may contain `{field}` placeholders that the app fills in.
- A tag with no glossary entry is shown as the tag itself, so new data never waits on translation.
- A tag cannot have text if longer tags exist beneath it (TOML forbids a key being both a value and a table); names therefore end in `.name`.

