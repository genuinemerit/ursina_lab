# DD-006: Grid Rendering

**Status:** Done — 20-Dec-2026
**Type:** Feature - Presentation, Infrastructure (config)
**Branch:** `develop`
**Design:** ADR-002 (presentation consumes domain models), ADR-003 amendment (flat-top, layout in the domain), ADR-005 §5 (text is an i18n tag), ADR-006 §1 (world frame)

---

## Overview

Replace the placeholder window with the map:

- draw the dataset's hexes from the domain layout, in the world frame (km, x east, y north), seen from above with north up;
- colour every tile by one layer's value on one day, for any layer kind (`num`, `enum`, `ref`, `refs`);
- switch layer and step through days with the keyboard, with a small heads-up display (HUD) showing the layer, the day and a legend;
- show all text through an **English glossary** that maps i18n tags to display text;
- keep colours, keys and the starting view in a new `display.toml`;
- set Ursina's asset folder to a project folder.

Borders, picking and camera controls come next (DD-007, DD-008, DD-009).

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **1 scene unit = 1 km.** World `(x_km, y_km)` maps to Ursina `(x, 0, z)` with `x = x_km`, `z = y_km`; the map lies in the ground plane | Ursina is y-up. Looking straight down, +z is up the screen, so north is up and east is right with no flips. At L0 the whole map is about 2,200 units across, well inside the camera's far clip (10,000). |
| D2 | **One mesh for all tiles**, with per-vertex colours (each hex is a fan of 6 triangles around its centre). Outlines are a second mesh of line segments, one per edge, using `edge_of` so shared edges are drawn once | One entity instead of 2,741 keeps the frame rate up at full L0. Changing layer or day only rewrites the colour list. DD-008 can pick a tile with a ray to the ground plane and `world_to_hex`, so per-tile entities are never needed. |
| D3 | The tiles drawn are the **dataset's extent** (`hexes_in_extent(dataset.spec, dataset.extent)`): 144 for the test bed | The grid shows what the dataset covers; the L0 extent in `grid.toml` is the largest possible map. |
| D4 | **Every layer can be drawn without configuration.** `display.toml` styles are optional overrides | Adding a layer to the registry stays a data edit (ADR-005 §7). |
| D5 | Colouring rules: `num` → a linear gradient (`low` → `high`) over the registry `range` (or the values present that day, if the layer has no range); `enum` → a colour per value; `ref` → a colour per id, plus `"none"`; `refs` → the average colour of the ids, `[]` as no data. A tile with no record that day gets the **no-data** colour | Covers every value kind. Averaging shows overlaps, such as the tile in both districts, without new machinery. |
| D6 | An enum value or catalog id with no configured colour gets a **stable generated colour**: a hue taken from a hash of the tag (`hashlib`, not `hash()`, which changes between runs), at fixed saturation and lightness | Polity and district catalogs will grow to hundreds of entries; hand-picking each colour is optional. Colours never change between runs. |
| D7 | Keys: **Tab / Shift+Tab** cycle through the dataset's layers (registry order); **`]` / `[`** step the day forward or back by `day_step` (100 days). The bindings live in `display.toml` | The test bed changes on days 500 (the drained marsh, a renamed province) and 1000 (the Kahilaqor occupation), so stepping the day shows time working. |
| D8 | The HUD is a top-left text panel: the layer's label and category, the day, and a legend. The legend shows enum values in registry order, num low/high with the unit, and the ids present on screen for ref/refs (at most `legend_max` entries, then "+N more"). Polity and district entries show their name on the current day (`name_on_day`). **Every label is a tag looked up in the glossary** (D13) | Display text is never stored in map data (ADR-005 §5); the glossary is the one place it lives. |
| D9 | **Perspective camera**, straight down over the extent's centre, at the height that fits the whole extent in view with a margin. No camera controls yet | DD-009 adds orbit, zoom and pan, which need a perspective camera; starting with one avoids switching later. |
| D10 | **No elevation as height.** The roadmap listed it as optional; it is moved to "Later" | The test bed has 12 spot heights, not a surface. Height needs the control-point fill (ADR-007), which is not built. |
| D11 | **Asset folder**: `app.toml` gains `[ursina] asset_folder = "assets"` (relative to `apps/saskan_grid/`). It is set, and added to Panda3D's model path, before `Ursina()` is created. The folder holds only a `.gitkeep` for now | Ursina fixes the folder at import from `sys.argv[0]`, which is `.venv/bin` under `poetry run`. Fonts, textures and the underlay (DD-009) will live in the asset folder. |
| D13 | **Glossary**: one TOML file per language, `map_data/glossary/<language>.toml`, shared by all datasets; `app.toml` gains `[i18n] language = "en"`. Keys are the tags themselves, written as TOML dotted keys or tables (`landform.hills = "Hills"` and `[landform]` / `hills = "Hills"` are the same entry), so a tag is its own path in the file. The loader flattens the file into tag → text and checks it against a JSON Schema (segment-shaped keys, string leaves). A **missing tag shows the tag itself**, so new data is never blocked by a missing translation | Matches the tag format exactly, needs no new key syntax, and reads well by hand. TOML forbids a key being both a text and a table, so `x.y` and `x.y.z` cannot both have text; names already end in `.name`, so this costs nothing. Falling back to the tag keeps the glossary optional while data grows; a later tool can list missing tags. |
| D14 | Label tags for things that are not catalog entries: `layer.<name>.name` for layers, `category.<name>` and `unit.<name>` for registry values, enum values as `<layer>.<value>` (DD-004: `landform.hills`), and `ui.*` for HUD text. HUD strings may contain `{day}`-style fields, filled in with `str.format_map` | Everything shown on screen comes from the glossary, including the HUD's own words, so a second language is one more file. |
| D12 | **Testing**: the logic that decides what to draw is pure Python, with no Ursina imports, and is fully tested. The Ursina modules only turn its results into entities and keys into calls. They are left out of the coverage target, as `main.py` is, and checked by running the app (see Acceptance) | Ursina needs a window and graphics context, and screen output is judged by eye anyway. Keeping the Ursina modules thin keeps what is untested small. |

## `display.toml`

```toml
# Saskan Grid display configuration. Colours are "#rrggbb" or "#rrggbbaa".

[view]
layer = "landform"     # layer shown at start; must be in the dataset
day = 0
day_step = 100         # days per key press
legend_max = 12        # most ref/refs legend entries

[keys]
next_layer = "tab"
previous_layer = "shift+tab"
day_forward = "]"
day_back = "["

[colors]
background = "#2b2b2b"
outline = "#1a1a1a"
no_data = "#555555"
outline_thickness = 1.5   # pixels

# Optional styles by layer name. Unstyled values get generated colours (D6).
[layers.surface]
land = "#a8c686"
water = "#4a7fb5"
mixed = "#8fb3a8"

[layers.landform]
plains = "#c8d99a"
hills = "#a9b97a"
mountains = "#8c7a6b"
plateau = "#b8a27a"
valley = "#9fc98a"
basin = "#7fae8f"
desert = "#e3cf9a"

[layers.elevation_m]     # num: gradient
low = "#3f7f4f"
high = "#f0ece0"

[layers.water_fraction]
low = "#c8d99a"
high = "#2f5f9f"

[layers.polity]          # ref: by id; quote ids that contain dots
none = "#6b6b6b"
```

`map_data/glossary/en.toml` (excerpt):

```toml
#:schema ../../src/saskan_grid/data/schemas/glossary.schema.json
# English display text, keyed by i18n tag (ADR-005 §5).

[ui]
hud.day = "Day {day}"
legend.no_data = "No data"
legend.none = "None"
legend.more = "+{count} more"

[layer]
landform.name = "Landform"
polity.name = "Polity"

[landform]
hills = "Hills"
mountains = "Mountains"

[province]
kahilaqor.name = "Kahilaqor"
test_fatunik.name = "Fatunik (test)"
test_fatunik.later_name = "Fatunik, renamed (test)"
```

The glossary written in this DD covers the HUD, the 7 test-bed layers, their categories and units, the enum values, and the names of the test-bed polities and districts.

`display.toml` checks at startup, each naming the file: a style for a layer that is not in the registry; an enum style value that is not in the layer's `values`; a `num` style without both `low` and `high`; a malformed colour; a starting layer not in the dataset; a non-positive `day_step`. The file is read like `grid.toml` and `app.toml`, with the existing config helpers.

## Modules

| Module | Ursina? | Contents |
| --- | --- | --- |
| `presentation/style.py` | no | `Rgba` (four floats, 0–1); `LayerStyle` (a colour per value or id; `low` / `high` for gradients); `DisplaySettings` (view, keys, colours, styles) |
| `presentation/scene.py` | no | `scene_point(WorldPoint)`; `tile_mesh(spec, tiles)` → vertices and triangles; `outline_mesh(spec, tiles)` → vertices and segments; `camera_fit(extent, fov, aspect, margin)` → height |
| `domain/models/glossary.py` | no | `Glossary(texts: Mapping[str, str])` with `text(tag, **fields) -> str` (the tag itself when missing) |
| `data/repositories/glossary_repository.py` | no | `load_glossary(path)`: read, check against `glossary.schema.json`, flatten nested tables into tags |
| `presentation/coloring.py` | no | `generated_color(tag)`; `tile_colors(definition, values, style, tiles, no_data)`; `legend(definition, values, style, legend_max)` → entries of label tag and colour |
| `presentation/view_state.py` | no | `ViewState(layers, index, day, day_step)` with `next_layer`, `previous_layer`, `day_forward`, `day_back` (each returns a new state) |
| `presentation/entities/grid_view.py` | yes | `GridView`: the tile mesh and the outline mesh; `recolor(colors)` |
| `presentation/entities/hud.py` | yes | `Hud`: the layer and day text and the legend swatches |
| `presentation/camera/top_down.py` | yes | `place_top_down(extent)`: sets the camera from `camera_fit` |
| `presentation/controllers/view_controller.py` | yes | `ViewController`: maps keys to `ViewState`, then recolours the grid and refreshes the HUD via `layer_on_day` |
| `infrastructure/config/display_config.py` | no | `load_display_settings(registry, path=None)` → `DisplaySettings` |
| `infrastructure/config/app_config.py` | no | `AppConfig.asset_folder`, `AppConfig.language` and the glossary path |
| `main.py` | yes | Loads config and dataset, sets the asset folder, creates the app and the views |

Apart from `Glossary`, the domain is not changed. Presentation uses `hexes_in_extent`, `hex_to_world`, `corner_to_world`, `tile_edges`, `edge_of`, `edge_corners` and `layer_on_day`.

## Tasks

- [x] `display.toml` and `display_config.py`, with checks and tests.
- [x] Pure presentation modules: `style.py`, `scene.py`, `coloring.py`, `view_state.py`, with tests: mesh counts (144 tiles → 1,008 vertices, 864 triangles; each edge drawn once), orientation (north up, east right), gradient ends and clamping, generated colours stable across runs, `refs` averaging, legend limits, state stepping and wrap-around.
- [x] Ursina modules: `GridView`, `Hud`, `place_top_down`, `ViewController`; `main.py` wiring.
- [x] Glossary: `Glossary` model, `glossary.schema.json`, `load_glossary`, `[i18n]` in `app.toml`, `map_data/glossary/en.toml` for the test bed; tests for flattening, schema errors, missing tags and `{field}` filling.
- [x] Asset folder: `app.toml` `[ursina]`, `AppConfig.asset_folder`, `apps/saskan_grid/assets/.gitkeep`.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules and config.
- [x] Docs: roadmap (DD-006 contents), CLAUDE.md (status, `presentation/` no longer empty, `display.toml`, the glossary), READMEs; ADR-005 §5 amendment (where display text lives: the glossary); this document → Done with an outcome section.

## Out of scope

- Derived polity borders and claim hatching (DD-007); picking and the tile inspector (DD-008); camera orbit, zoom and pan (DD-009)
- Elevation as height (D10); rivers, roads, coastlines
- Languages other than English; a tool that lists missing glossary tags
- The reference underlay (DD-010)

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- `tools/run/run_saskan_grid` opens the test bed: 144 outlined hexes, north up, coloured by `landform`, with the HUD showing "Landform", "Day 0" and a legend in English.
- Polity and district legends show names on the current day; the test Fatunik province's name changes at day 500.
- Removing an entry from `en.toml` shows its tag instead; nothing fails.
- Tab cycles through all 7 layers; every layer draws, including `polity`, `claims` and `districts`, without extra configuration.
- Stepping the day changes the marsh at `[-2, 1]` from basin to plains at day 500, and shows Kahilaqor's claim from day 1000 in `claims`.
- The console no longer reports `.venv/bin` as the asset folder.
- Breaking any `display.toml` check gives a clear error naming the file.

## Resolved questions

1. Keys: Tab / Shift+Tab for layers, `]` / `[` for days, 100 days per step (D7).
2. Labels: a small English glossary looked up by i18n tags, not raw tags (D8, D13, D14).
3. Borders: derived polity borders get their own DD next, ahead of picking (roadmap renumbered: DD-007 borders, DD-008 picking, DD-009 camera, DD-010 underlay, DD-011 polish).

## Outcome

- 414 tests pass (323 before, 91 new). The pure presentation modules, the glossary and the config loaders are at 100% coverage. The Ursina modules (`entities/`, `camera/`, `controllers/`) and `main.py` are not unit-tested (D12). black, mypy (strict), pylint (10.00) and the doctests are clean.
- Checked by rendering: screenshots of every layer, plus scripted key presses on the real controller (Tab visits all 7 layers and wraps; Shift+Tab goes back; `]` / `[` step 100 days). The asset folder reported at start-up is `apps/saskan_grid/assets`.
- The test bed shows as described in Acceptance. The marsh changes at day 500, the test Fatunik province is renamed at day 500, the Kahilaqor claim appears at day 1000, and the overlap tile in `districts` shows the mix of both colours.

Changes from the draft, all small:

- `frame.py` (`FrameBuilder`) works out a whole frame (tile colours and HUD text) for a view state, so the controller only routes keys. `HudWriter` replaces the `hud_content` function, and `Colorer` replaces `tile_colors`.
- `load_configured_map()` returns a `ConfiguredMap` (registry, dataset, glossary, layer order); `load_configured_dataset()` remains.
- `[view] fit_margin` was added. The camera fit pads the extent by one circumradius, because the extent bounds hex centres and edge hexes were clipped otherwise.
- The outline mesh is drawn after the tiles with no depth test (Ursina's `always_on_top`). At about 1,000 km up, a small height or a depth offset is lost in depth precision. This works because the map is flat; it will need revisiting if elevation becomes height.
- Generated colours take hue, lightness and saturation from separate bytes of the digest, so similar hues still look different. Some test-bed polities still get similar colours. `display.toml` can set any of them.
- Ref and refs legends list "none" first ("Unclaimed" in English), then sort by display name, not by id.
- The glossary also covers `polity_title.*`, `district_kind.*` and `source.*` names, ready for the inspector (DD-008).
- `pyproject.toml` lets pylint import Panda3D's compiled modules (`extension-pkg-allow-list`).
