# Polity border import: scratch

Written by `saskan-import-polities` (DD-018, DD-019).

- Settings: `import_polities.toml (packaged)`
- Border map: `references/Saskantinon_and_neighbors.webp` (source `source.saskan_lands`)
- Compared with: `references/Saskan_geo_only_map.webp`
- Ignored boxes (pixels): [2580, 1785, 2995, 1875]
- Lines: at least 30 darker, value at most 120, thickened 5 px; edge frame 12 px; working scale 0.5
- Tiles: a record needs 0.05 of the tile in a polity's area; review below purity 0.7

## Seeds

- `land.saskantinon` at [1400, 1000]
- `land.wesshewen` at [1350, 30], [1800, 24]
- `zone.krunkinotto` at [60, 240]
- `land.ilyushan` at [2700, 120]
- `zone.cushan_wilds` at [2950, 750]
- `land.aranzen` at [120, 1350], [165, 1950]
- `zone.forgh` at [2900, 1300]
- `land.komikol` at [900, 2160], [1560, 2130], [1545, 1905], [2100, 2220]
- `zone.remarii_islands` boxes [2650, 1900, 3072, 2304]

## Tiles

| Polity | Tiles |
| --- | ---: |
| `land.aranzen` | 69 |
| `land.ilyushan` | 103 |
| `land.komikol` | 1 |
| `land.wesshewen` | 32 |
| `zone.cushan_wilds` | 55 |
| `zone.forgh` | 48 |
| `zone.krunkinotto` | 29 |
| `zone.remarii_islands` | 20 |
| kept from other sources (see below) | 1504 |
| no record (open sea, off the image) | 220 |
| **total** | **2081** |

## To review: purity below 0.7

- `land.aranzen`: 2 tile(s)
  `tiles = [[-26, 15], [-21, 14]]`
- `land.ilyushan`: 2 tile(s)
  `tiles = [[18, -21], [19, -20]]`
- `land.wesshewen`: 5 tile(s)
  `tiles = [[-24, -5], [-21, -6], [-16, -9], [3, -19], [5, -20]]`
- `zone.cushan_wilds`: 2 tile(s)
  `tiles = [[20, -16], [23, -20]]`
- `zone.krunkinotto`: 2 tile(s)
  `tiles = [[-25, -2], [-25, -1]]`

## Filled from their neighbours

14 tile(s) no seed reached (usually under a label) took the polity all their neighbours share: `tiles = [[-27, 19], [-22, -7], [-21, -7], [-20, -8], [-19, -8], [-18, -9], [-17, -9], [-5, -3], [-3, -4], [-1, -5], [0, 14], [1, -6], [20, -24], [22, -25]]`

## Land no seed reached

3 tile(s), nothing imported (a record they already have is kept); give them a seed, or a polity by hand: `tiles = [[3, 8], [4, 7], [4, 8]]`

## Refined

None.

## Agrees, already more specific

- 0 tile(s) already have this value from another source; kept.
- 1504 tile(s) already have a narrower polity within this one; kept.

## Conflicts

None.

## No longer covered

None.
