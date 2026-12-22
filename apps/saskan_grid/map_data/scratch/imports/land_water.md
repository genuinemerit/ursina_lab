# Land/water import: scratch

Written by `saskan-import-land-water` (DD-012).

- Image: `references/Saskan_geo_only_map.webp` (source `source.saskan_map`)
- Ignored boxes (pixels): [2580, 1785, 2995, 1875]
- Water colour: hue 160–240°, saturation 20–255, value 30–140
- Mask: gaps up to 7 px filled, water under 9 px wide dropped
- Surface: land below 0.1, water from 0.9; water_fraction in steps of 0.05

## Tiles

| Surface | Tiles |
| --- | ---: |
| land | 1675 |
| water | 234 |
| mixed | 168 |
| off the image or ignored | 4 |
| **total** | **2081** |

Surface changed since the last import from this source: 0 tile(s).

## Conflicts

None: no tile holds a record from another source.
