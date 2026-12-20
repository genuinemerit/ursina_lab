# DD-010: Reference Underlay

**Status:** Done — 20-Dec-2026
**Type:** Feature - Domain, Data, Presentation, Infrastructure (config)
**Branch:** `develop`
**Design:** ADR-006 §1 (world frame and origin), ADR-007 §3–4 and "Inkarnate map" (sources, alignment stored with the source, underlay as the highest-value use)

---

## Overview

Show the Inkarnate map (`Saskan_map.jpg`) under the hex grid, aligned to the world km frame, so the grid can be compared with the art and data can be authored against it:

- the image lies flat under the tiles, placed by an **alignment stored with its source entry**;
- a key steps the **tile opacity** (100% → 60% → 30% → 0%), so the map shows through the tiles; borders, selection and the panels stay fully drawn;
- the camera may pan and zoom out over the **whole image**, not only the dataset's tiles.

The land/water import that reads the same image is DD-012 (renumbered). It writes to the scratch dataset (DD-011) that covers the whole map.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **The image moves** from `docs/references/` to `apps/saskan_grid/map_data/references/Saskan_map.jpg`, unchanged. Docs link to the new place; `saskan_map.pdf` (labelled copy) stays in `docs/references/` | The app now reads it as data, and data lives under `map_data/`. One copy. The JPEG is already compressed (2.2 MB); compressing it again would lose detail for little gain. |
| D2 | **Alignment stored with the source (ADR-007 §4)**: a source entry may carry an `image` table: `file` (relative to the map data root), `width_px`, `height_px`, `km_per_px` and `origin_px` (the pixel at the world origin). `source.saskan_map` gets `km_per_px = 0.643`, `origin_px = [1536, 1152]`, 3072 × 2304 px | Done once, used by both the underlay and the DD-012 importer. Sizes are stored rather than read from the file, so loading data never opens images. |
| D3 | A dataset names its underlay: `underlay = "source.saskan_map"` in `dataset.toml` (optional; must be a source with an `image`). The test bed gets one | Each dataset chooses its reference; the scratch dataset (DD-011) uses the same one. |
| D4 | Domain: `ImageAlignment` (on `Source`), and pure `image_extent(alignment) -> Extent`, `pixel_to_world` and `world_to_pixel` in `domain/services/alignment.py` | World-frame math; the importer needs `world_to_pixel` to sample tiles. |
| D5 | **Drawing**: one textured quad at map level, drawn first (Panda3D "background" bin) with no depth write, so tiles, lines and marks draw over it. Tiles get vertex alpha from the current opacity step. The texture loads at full size (no power-of-two shrink) | Simple and correct on a flat map, at any tilt. At 0.643 km/px, a 40 km hex covers about 62 px, so the full resolution is worth keeping. |
| D6 | **Tile opacity steps**: `[underlay] tile_opacity_steps = [1.0, 0.6, 0.3, 0.0]` and a new `cycle_tile_opacity` key (`u`), shown in the help panel; the HUD subtitle shows the opacity when it is below 100% | Chosen over an image-opacity slider: no UI widget, and the map reads best with tiles fading out over it. |
| D7 | **Camera area**: the target may move over the padded dataset extent **combined with** the image extent; `max_distance` is measured from the distance that fits that whole area. The start view still fits the dataset | Lets you look around the whole map from a small dataset, without changing the start view. |
| D8 | **Alignment check** before closing: hover over places whose pixel positions are read from the image, e.g. Byenung (about px 1791, 1308 → x 164 km, y −100 km), and check that their tiles sit on them in the app. If the scale bar reading is off, correct `source.saskan_map` and ADR-007 | The 0.643 km/px figure comes from reading a scale bar by eye; everything placed on the map depends on it. |

## Modules

| Module | Ursina? | Contents |
| --- | --- | --- |
| `domain/models/catalog.py` | no | `ImageAlignment`; `Source.image: ImageAlignment | None` |
| `domain/models/dataset.py` | no | `Dataset.underlay: str | None`, checked against the sources |
| `domain/services/alignment.py` | no | `image_extent`, `pixel_to_world`, `world_to_pixel` |
| `data/schemas/sources.schema.json`, `dataset.schema.json`; `data/repositories/map_repository.py` | no | The `image` table and the `underlay` key; `file` resolved against the map data root |
| `presentation/style.py`; `infrastructure/config/display_config.py` | no | `ViewSettings.tile_opacity_steps` (read from `[underlay]`); `Action.CYCLE_TILE_OPACITY` |
| `presentation/view_state.py`, `frame.py`, `hud_content.py` | no | Opacity step in `ViewState`; tile colours carry it as alpha; HUD subtitle note |
| `presentation/entities/underlay_view.py` | yes | `UnderlayView(path, extent)`: the textured quad |
| `presentation/controllers/view_controller.py`, `main.py`, `camera` start | yes | The new key, the view, the camera area |

## Tasks

- [x] Move the image; update links in README, CLAUDE.md, ADR-006/007, `grid.toml`, `display.toml` and `grid.py` comments.
- [x] `ImageAlignment`, `Source.image`, `Dataset.underlay`, schemas and loader, with tests (an image table with bad sizes or a missing file, an underlay naming an unknown source or one with no image).
- [x] `alignment.py` with tests: the image corners and origin map as expected; `world_to_pixel` reverses `pixel_to_world` (hypothesis).
- [x] Opacity steps in state, frame and HUD; `[underlay]` and the key in `display.toml`; loader checks (steps in [0, 1], at least one); help line and glossary, with tests.
- [x] `UnderlayView`, tile alpha in `GridView`, camera area and limits, wiring.
- [x] Alignment check (D8) with screenshots at each opacity step.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules.
- [x] Docs: roadmap, CLAUDE.md, READMEs, ADR-007 note (where the image lives, the alignment format); this document → Done with an outcome section.

## Out of scope

- Land/water and any other extraction from the image (DD-012, renumbered)
- Several underlays, or switching between them; image opacity or colour adjustments
- Warping or rotating the image (it is aligned by scale and origin only, as ADR-007 says)
- Elevation hints from image lightness (ADR-007, later)

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- In the app, the map image sits under the test bed, aligned (D8); `u` steps the tile opacity and the HUD shows it; the camera can pan and zoom out over the whole image.
- Hover, selection, borders and the panels work at every opacity step.
- Breaking the `image` table, the `underlay` key or the `[underlay]` settings gives a clear error naming the file.

## Outcome

- 535 tests pass (510 before, 25 new). The alignment services, the new model and loader checks, the opacity steps and the `union` helper are at 100% coverage. `UnderlayView` and the wiring are checked by running the app. black, mypy (strict), pylint (10.00) and the doctests are clean.
- **The scale was corrected (D8).** At full resolution the scale bar's end ticks are 390 px apart (centres at columns 2592 and 2982), not 389, so the scale is **0.641 km/px** (it was 0.643). That is about 3 km at the image edges. Updated:
  - `source.saskan_map`;
  - the inspector's corner origin, now `-984.6, 738.5` (the image's top-left corner);
  - ADR-007 (amendment), and the map size in ADR-006 and `grid.toml`.
- **The alignment checks out.** Town dots were located at full resolution: Byenung at px (1792, 1308), Beshquahoek at px (1348, 915). In the app, zoomed in at 30% tile opacity:
  - Byenung's dot sits inside its tile, 9 km from the centre, as computed;
  - Beshquahoek's dot sits on its tile's east edge, 18 km east and 8 km south of the centre, as computed.
- Screenshots show all four opacity steps, with the HUD noting "Tiles 60%" and so on. Borders, hatching, selection and the panels stay drawn at each step, and the whole image is in view zoomed fully out. The DD-008 picking round trip passes at 0% opacity (144 tiles, no mismatches).

Changes from the draft, all small:

- **No `UnderlaySettings` class.** The opacity steps live in `ViewSettings.tile_opacity_steps`, read from the `[underlay]` table, because `DisplaySettings` is at pylint's eight-attribute limit.
- **The opacity step is part of `ViewState`** (`opacity_steps`, `opacity_index`, `with_tile_opacities`, `next_tile_opacity`), next to the layer and the day.
- **`Dataset.underlay_image`** gives the underlay's alignment directly. The underlay check runs in the loader (so the error names `dataset.toml`) and in the model.
- **The image file must exist** under the map data root when the dataset loads.
- **`max_distance` is measured from the view that fits the whole roaming area** (D7). With the test bed, the farthest zoom is now about 7,100 km.
- The texture loads at full size: Ursina enables `textures-auto-power-2`, which keeps non-power-of-two textures where the GPU supports them.

