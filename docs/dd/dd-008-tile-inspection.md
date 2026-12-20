# DD-008: Tile Selection & Inspection

**Status:** Done — 20-Dec-2026
**Type:** Feature - Domain, Presentation, Infrastructure (config)
**Branch:** `develop`
**Design:** ADR-002 (presentation consumes domain models), ADR-005 §5–6 (tags, time), ADR-007 §3 (every value has a source), ADR-008 §1 (resolved polities)

---

## Overview

Point at the map and ask what is there:

- a faint outline follows the mouse; a **left click selects** a tile; Escape or a click off the map clears the selection;
- the selected tile gets a bright outline and a light fill;
- an **inspector panel** (top right) lists the tile's address, its resolved land, region and province, and every layer's value on the day shown, with the record's **source and days**;
- the panel follows the selection, the day and the layer; the selection stays when either changes.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **Picking by ray**: the mouse position is turned into a ray through the camera lens; the pure `ground_hit(origin, direction)` intersects it with the map plane (y = 0), and `world_to_hex` gives the tile. A tile not among those drawn selects nothing | No colliders on 144 (or 2,741) tiles. The same code keeps working when DD-009 tilts and moves the camera. |
| D2 | **Hover and select**: a faint outline follows the mouse over the map; `left mouse down` selects; Escape (configurable) or a click off the map clears | Hover makes aiming easy and reuses the picking. |
| D3 | **Highlight**: the selected hex gets a bright thick outline and a light see-through fill. **No raise** | The camera looks straight down, so a raised tile would look the same. Raise can be reconsidered with tilt (DD-009). |
| D4 | Draw order (Panda3D "fixed" bin, no depth test, as in DD-007): tile outline, selection fill, border overlay, hover outline, selection outline | The fill tints the tile without hiding borders; the selection outline stays on top. |
| D5 | **Inspector content** for the selected tile on the day shown: the address `[q, r]` (as written in layer files) and the km position; the resolved land, region and province (`polity_at`), by name on that day; then every layer in registry order with its value and, under it, the record's **source name and days** ("always", "since day 500", "until day 1000", "days 500 to 1000"). No record gives "No data" | The address is how a tile is found in the data. Source and days are what checking or editing the data needs (ADR-007 §3). |
| D6 | Value text: num as `{value:g} {unit}`; enum through `<layer>.<value>`; ref by the entry's name on the day (`"none"` as "Unclaimed"); refs as names joined by ", ", an empty list as "None"; missing glossary text falls back to the tag, as in the HUD | Same labelling rules as the HUD legend (DD-006 D14). |
| D7 | All panel text comes from the glossary: new `ui.inspector.*` tags and `polity_level.*` labels | ADR-005 amendment: display text lives in the glossary. |
| D8 | Domain: `record_on_day(layer, tile, day) -> LayerRecord | None` in `timeline.py`; `value_on_day` is rebuilt on it | The panel needs the whole record (source, validity), not only the value. |
| D9 | `display.toml`: `[keys] clear_selection`; `[selection]` (outline colour and thickness, fill colour, hover colour and thickness); `[inspector]` (panel width, text scale, position origin); `[window] show_fps` (default true) | The FPS counter shares the top-right corner with the panel; making it a setting lets it be turned off. |

## Panel example

Test bed, tile `[0, -1]` (Kahilaqor), day 1000:

```text
Tile [0, -1]
988 km E, 701 km S

Land       Saskan Lands
Region     Fatunik Dominion
Province   Kahilaqor

Elevation      No data
Water fraction No data
Surface        Land          Test bed, always
Landform       Valley        Test bed, always
Polity         Kahilaqor     Test bed, always
Claims         Kahila Lands  Test bed, since day 1000
Districts      Cultural area (test)   Test bed, always
```

The marsh `[-2, 1]` reads "Basin · Test bed, until day 500" on day 499 and "Plains · Test bed, since day 500" on day 500.

New glossary entries (English):

```toml
[ui.inspector]
title = "Tile [{q}, {r}]"
position = "{east:.0f} km E, {south:.0f} km S"
source = "{source}, {days}"
always = "always"
since = "since day {day}"
until = "until day {day}"
between = "days {start} to {end}"
empty = "None"

[polity_level]
land = "Land"
region = "Region"
province = "Province"
```

## Modules

| Module | Ursina? | Contents |
| --- | --- | --- |
| `domain/services/timeline.py` | no | `record_on_day(layer, tile, day)` |
| `presentation/picking.py` | no | `ground_hit(origin, direction) -> WorldPoint | None`; `pick(spec, tiles, origin, direction) -> HexCoord | None` |
| `presentation/inspector_content.py` | no | `InspectorWriter(dataset, glossary, layer_order, origin)` with `content(tile, day) -> InspectorContent` (title, position line, politics rows, layer rows of label, value and source) |
| `presentation/style.py` | no | `SelectionStyle`, `InspectorSettings`, `KeySettings.clear_selection`, `ViewSettings.show_fps` |
| `presentation/entities/selection_view.py` | yes | `SelectionView`: hover outline, selection outline and fill; `hover(tile)`, `select(tile)` |
| `presentation/entities/inspector_panel.py` | yes | `InspectorPanel`: `show(content)`, `hide()` |
| `presentation/controllers/view_controller.py` | yes | Mouse ray each frame for hover; click and Escape; refreshes the panel on selection, day or layer change |
| `infrastructure/config/display_config.py` | no | Reads the new tables and key |

## Tasks

- [x] `record_on_day`, with tests; `value_on_day` built on it.
- [x] `picking.py` with tests: hits from straight above and at an angle, rays pointing away or parallel (no hit), points off the drawn tiles (no tile).
- [x] `inspector_content.py` with tests: the panel example above, the marsh on days 499 and 500, a sea tile (no politics), a Krunkinotto tile (no region or province: "None"), each days wording, and an empty glossary (tags shown).
- [x] Styles, `display.toml`, loader checks and glossary entries, with tests.
- [x] `SelectionView`, `InspectorPanel`, controller changes, `show_fps` in `main.py`.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules.
- [x] Docs: roadmap, CLAUDE.md, READMEs; this document → Done with an outcome section.

## Out of scope

- Selecting several tiles, edges or corners; editing values (a later authoring DD)
- Ignoring clicks that land on the HUD (it sits beside the map)
- Raised or glowing highlight (D3); camera controls (DD-009)

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- In the app, the hover outline follows the mouse; clicking a tile shows the panel as in the example; stepping the day updates it; Escape and clicking off the map clear it.
- With `show_fps = false` the FPS counter is gone.
- Breaking any new `display.toml` check gives a clear error naming the file.

## Outcome

- 481 tests pass (448 before, 33 new). `picking.py`, `labels.py`, `inspector_content.py`, `record_on_day` and the config loader are at 100% coverage. `SelectionView`, `InspectorPanel`, the controller and `main.py` are checked by running the app. black, mypy (strict), pylint (10.00) and the doctests are clean.
- A scripted check projects every tile's centre to the screen, aims the mouse ray there and picks the same tile back (no mismatches); a point off the map picks nothing. Onscreen screenshots show the hover and selection outlines, the fill and the panel as in the example; stepping to day 900 updates it, and Escape clears it.

Changes from the draft, all small:

- **No `hex_outline`.** The hover and selection outlines reuse `outline_mesh(spec, [tile])` and the fill reuses `tile_mesh`.
- **`show_fps` lives in `ViewSettings`.** A separate `WindowSettings` would push `DisplaySettings` past pylint's eight-attribute limit. `[window]` is optional and `show_fps` defaults to true.
- **Shared `labels.py`.** `Labeler` turns any layer value into text (numbers with units, enum values, catalog names, comma-joined lists). The HUD legend and the panel both use it, so they always agree.
- **`FrameBuilder` holds the `InspectorWriter`.** The controller still takes four arguments, and its views are one `Views` named tuple (grid, HUD, borders, selection, panel).
- **Clicks and hover over the panel are ignored.** In a 1280 × 800 window the panel covers the map's top-right corner, so a click there would otherwise select the tile underneath. The HUD sits beside the map and is not checked.
- **Positions read from the map's north-west corner** (asked for during play-testing). The panel gives km east and south of the top-left corner of `Saskan_map.jpg`, so every tile on the map reads positive. The corner is `[inspector] origin_x_km = -987.6`, `origin_y_km = 740.7` (pixel 0, 0 under the ADR-007 alignment). This affects display only: the world frame, origin and tile addresses are unchanged (ADR-006 §1). Values near zero never read "-0".
- **Draw order slots:** tile outline 0, selection fill 1, overlay groups from 2 (`FIRST_SLOT`), hover outline 50, selection outline 51.
- The default selection style is a 4 px `#ffd84a` outline over a `#ffffff30` fill, with a 2 px `#ffffffb0` hover outline. The panel is 0.62 UI units wide at text scale 0.8.
