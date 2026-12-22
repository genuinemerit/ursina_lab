# Polity border import: scratch

Written by `saskan-import-polities` (DD-018, DD-019).

- Settings: `/home/dave/Dropbox/Code/active/ursina_lab/apps/saskan_grid/src/saskan_grid/infrastructure/config/import_polities_regions.toml`
- Border map: `references/Saskan_regions.webp` (source `source.saskan_regions`)
- Compared with: `references/Saskan_geo_only_map.webp`
- Ignored boxes (pixels): [2580, 1785, 2995, 1875]
- Lines: at least 30 darker, value at most 120, thickened 5 px; edge frame 12 px; working scale 0.5
- Tiles: a record needs 0.05 of the tile in a polity's area; review below purity 0.7

## Seeds

- `region.covenant_of_varkaar` at [600, 360]
- `region.fatunik_dominion` at [1800, 500]
- `region.weir_lands` at [120, 760]
- `region.eelan` at [440, 760]
- `region.settan_lands` at [1000, 1400]
- `region.outer_lands` at [2300, 1520]
- `region.arq` at [2000, 2000]
- `region.west_komikols` at [1100, 2020]
- `region.east_komikols` at [2300, 2150]
- `region.komikols_islands` at [1560, 2130], [1740, 1750] boxes [1450, 1840, 1650, 2040]
- `land.wesshewen` at [1350, 30], [1800, 24]
- `zone.krunkinotto` at [60, 240]
- `land.ilyushan` at [2700, 120]
- `zone.cushan_wilds` at [2950, 750]
- `land.aranzen` at [120, 1350], [165, 1950]
- `zone.forgh` at [2900, 1300]
- `zone.remarii_islands` boxes [2650, 1900, 3072, 2304]

## Tiles

| Polity | Tiles |
| --- | ---: |
| `region.arq` | 65 |
| `region.covenant_of_varkaar` | 170 |
| `region.east_komikols` | 63 |
| `region.eelan` | 36 |
| `region.fatunik_dominion` | 538 |
| `region.komikols_islands` | 20 |
| `region.outer_lands` | 213 |
| `region.settan_lands` | 228 |
| `region.weir_lands` | 59 |
| `region.west_komikols` | 116 |
| kept from other sources (see below) | 356 |
| no record (open sea, off the image) | 217 |
| **total** | **2081** |

## To review: purity below 0.7

- `region.arq`: 2 tile(s)
  `tiles = [[9, 5], [13, 9]]`
- `region.covenant_of_varkaar`: 9 tile(s)
  `tiles = [[-26, 1], [-25, 0], [-23, -4], [-19, 2], [-17, 2], [-13, 1], [-9, -7], [-9, -1], [-6, -5]]`
- `region.east_komikols`: 2 tile(s)
  `tiles = [[16, 6], [18, 5]]`
- `region.eelan`: 3 tile(s)
  `tiles = [[-23, 9], [-18, 2], [-17, 5]]`
- `region.fatunik_dominion`: 27 tile(s)
  `tiles = [[-18, 6], [-15, 3], [-14, 2], [-13, 8], [-11, -10], [-11, 0], [-10, -12], [-10, -10], [-10, -8], [-9, -9], [-9, 6], [-8, -14], [-7, -6], [-7, -2], [-6, -6], [-6, -3], [-6, 6], [-4, 5], [2, -19], [6, -5], [8, -6], [10, -23], [13, -8], [15, -22], [16, -22], [19, -18], [22, -16]]`
- `region.outer_lands`: 7 tile(s)
  `tiles = [[-4, 4], [-2, 1], [6, 6], [13, 3], [17, -10], [20, -12], [22, -12]]`
- `region.settan_lands`: 11 tile(s)
  `tiles = [[-22, 12], [-22, 13], [-20, 15], [-19, 9], [-14, 8], [-10, 17], [-7, 6], [-6, 15], [-5, 6], [-2, 4], [1, 4]]`
- `region.weir_lands`: 3 tile(s)
  `tiles = [[-27, 15], [-24, 14], [-23, 8]]`
- `region.west_komikols`: 3 tile(s)
  `tiles = [[-15, 19], [-12, 17], [-5, 14]]`

## Filled from their neighbours

2 tile(s) no seed reached (usually under a label) took the polity all their neighbours share: `tiles = [[11, 12], [13, 11]]`

## Land no seed reached

None.

## Refined

None.

## Agrees, already more specific

- 356 tile(s) already have this value from another source; kept.
- 0 tile(s) already have a narrower polity within this one; kept.

## Conflicts

None.

## No longer covered

None.
