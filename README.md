# Saskan Grid

Saskan Grid is a prototype for putting the Saskan Lands on a map: a hexagonal grid that carries geography, politics and population, can show any day in the world's history, and will eventually zoom from the whole realm down to a single street. It is built in Python on the [Ursina](https://www.ursinaengine.org/) engine, and is intended to become part of the `sask` game.

The prototype is about **where things are**. Relationship-heavy lore (how peoples relate, histories, what each people calls the others) belongs to a separate lore-graph prototype; the two share stable ids so they can be joined later.

**Status:** the grid geometry is done and tested, and map data loads from TOML: a property registry, layers with history over time, and a small test-bed map, and polities and districts can be queried for any day. The app draws the test-bed map from above, coloured by any layer on any day, with a legend in English and polity borders derived for the day shown. Clicking a tile shows what it holds on that day, and the view can be zoomed, panned, rotated and tilted. The Inkarnate map can be shown under the grid, aligned to it. The app opens on a full-size grid covering the whole map (about 2,100 hexes of 40 km), with land and water imported from the map. Page Down on a selected tile shows it as a patch of 2 km hexes, the first step toward street-level detail. Dragging with the mouse measures distances, and Shift+clicking tiles collects them into a list ready to paste into the map data. To work on the map data, see [the data guide](docs/user/data-guide.md). See the [documentation](docs/README.md) and [roadmap](docs/dd/roadmap.md).

## Grid design

### Hexes, coordinates and directions

- **Cube coordinates** `(q, r, s)` with `q + r + s = 0`. Distance, neighbours and rings are simple, well-known formulas ([Red Blob Games](https://www.redblobgames.com/grids/hexagons/)).
- **Flat-top hexes**, fixed in the world. A hex has sides facing N, NE, SE, S, SW, NW, and corners at NE, E, SE, SW, W, NW.

### A world measured in kilometres

- Every level of the grid sits in one **world frame**: x east, y north, in km, with the origin at the centre of the [Saskan map](apps/saskan_grid/map_data/references/Saskan_map.jpg). Kilometres are for map maths only, never for the game's own lore.
- The hex size and the area covered are **configuration** (`grid.toml`), not constants. The realm level uses 40 km hexes over the mapped lands plus a 120 km margin: about 2,700 hexes. Enlarging the area never renumbers existing hexes.
- Data is stored in **real units** (m, km, km², people, km/day, fractions), never per hex. "Three hexes from the capital" is computed for display, never stored, so data stays valid if the hex size changes.

### Tiles, edges and corners

Information can sit on a **tile** (a hex), an **edge** (the side two hexes share) or a **corner** (where three meet). Each hex owns its N, NE and SE edges and its E and W corners, so every edge and corner has exactly one address.

- Rivers run along edges and join at corners; roads run through tiles.
- Coastlines and borders are **derived** where neighbouring tiles differ, never drawn and stored.
- Curves are drawn from the stored connections with seeded variation, so the same map always looks the same.

### Zoom levels

Four grid levels share the world frame, each 20 times finer than the last: **40 km** (realm), **2 km** (region), **100 m** (local) and **5 m** (site: streets, rooms). Each level is its own continuous grid, stored only where detail has been authored or generated. Each property declares how it combines from fine to coarse (sum, mean, most common), so the levels stay consistent. Only the realm level is built so far.

### Map data

- **Layers** hold one property over one grid level (elevation, landform, polity, population density); **catalogs** hold named things (polities, settlements, rivers, sources). Layers refer to catalog entries by id.
- Layers are declared in a TOML **property registry**, so adding a property is a data edit, not a code change.
- **Time** is a whole number of days. Every record carries a validity interval, so the map can be shown as it was on any day.
- **Text** is stored as i18n tags (`settlement.byenung.name`), never as display text.
- Polities nest as land → region → province, with time-limited membership; each tile names the most specific polity known for it. Districts (a town's hinterland, a cultural area) are named areas outside that hierarchy and may overlap. Population is mostly computed from rules rather than typed in per hex.

## Architecture

The code is split into four layers:

| Layer | Role |
| --- | --- |
| **Domain** | Pure Python: hex maths, layout, map models and queries. No files, no rendering. |
| **Data** | TOML map data and its JSON Schemas; repositories that load and check it. |
| **Presentation** | Ursina: draws the domain's world in 3D, handles input and camera. |
| **Infrastructure** | TOML configuration and the wiring between layers. |

Geometry lives in the domain, so rendering, import tools and the eventual game all use the same coordinates. External sources (the painted map, spreadsheets, vector drawings) come in through dedicated importers, and once imported the project data is the master copy.

Key decisions are recorded in [architecture decision records](docs/adr/).

## License

MIT
