# Land/water import: scratch

Written by `saskan-import-land-water` (DD-012).

- Image: `references/Saskan_map.jpg` (source `source.saskan_map`)
- Water colour: hue 160–240°, saturation 20–255, value 30–140
- Mask: gaps up to 7 px filled, water under 9 px wide dropped
- Surface: land below 0.1, water from 0.9; water_fraction in steps of 0.05

## Tiles

| Surface | Tiles |
| --- | ---: |
| land | 1673 |
| water | 231 |
| mixed | 177 |
| off the image | 0 |
| **total** | **2081** |

## Conflicts

None: no tile holds a record from another source.
