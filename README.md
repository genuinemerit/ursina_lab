# Saskan Grid

Saskan Grid is a prototype that puts the Saskan Lands on a map. The map is a hexagonal grid that carries geography, politics and population. It can show any day in the world's history, and one day it will zoom from the whole realm down to a single street. It is written in Python with the [Ursina](https://www.ursinaengine.org/) engine, and it will become part of the `sask` game.

The prototype is about **where things are**. Lore about relationships (how peoples relate, their histories, what each people calls the others) belongs to a separate lore-graph prototype. The two share stable ids, so they can be joined later.

**Status.** What works today:

- The grid geometry is done and tested.
- Map data loads from TOML files: a register of properties, layers that change over time, and named polities and districts that can be looked up for any day.
- The app shows the whole map (about 2,100 hexes of 40 km) from above, coloured by any layer on any day, with a legend in English and polity borders.
- Land and water are imported from the painted map, and that map can be shown under the grid.
- Click a tile to see what it holds on that day. The view can be zoomed, moved, turned and tilted.
- Page Down on a selected tile shows it as about 400 hexes of 2 km: the first step toward street-level detail.
- Drag with the mouse to measure a distance. Shift+click tiles to collect them into a list that is ready to paste into the map data.

To work on the map data, see [the data guide](docs/user/data-guide.md). See also the [documentation](docs/README.md) and the [roadmap](docs/dd/roadmap.md).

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

Four grid levels share the world frame, each 20 times finer than the last: **40 km** (realm), **2 km** (region), **100 m** (local) and **5 m** (site: streets, rooms). Each level is its own continuous grid, stored only where detail has been authored or generated. Each property declares how it combines from fine to coarse (sum, mean, most common), so the levels stay consistent. The realm level holds the data; the 2 km level can be viewed, with values handed down from the realm level.

### Map data

- **Layers** hold one property over one grid level (elevation, landform, polity, population density); **catalogs** hold named things (polities, settlements, rivers, sources). Layers refer to catalog entries by id.
- Layers are declared in a TOML **property registry**, so adding a property is a data edit, not a code change.
- **Time** is a whole number of days. Every record carries a validity interval, so the map can be shown as it was on any day.
- **Text** is stored as i18n tags (`settlement.byenung.name`), never as display text.
- Polities nest as land → region → province, with time-limited membership; each tile names the most specific polity known for it. Zones are named areas outside the lands that are not lands themselves, such as wilds or island groups. Districts (a town's hinterland, a cultural area) are named areas outside that hierarchy and may overlap. Population is mostly computed from rules rather than typed in per hex.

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

The code is under the MIT License (see [LICENSE](LICENSE)).

The Saskan Lands content is **not** under the MIT License. The map data (`apps/saskan_grid/map_data/`), the reference maps (`docs/references/`), and the names, places and lore in them are © 2026 Genuine Merit Productions, all rights reserved. The reference map was made with Inkarnate.
