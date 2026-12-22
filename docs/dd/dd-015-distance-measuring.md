# DD-015: Distance Measuring & Tile Collecting

**Status:** Done — 22-Dec-2026 (drafted 20-Dec-2026; tile collecting added 22-Dec-2026)
**Type:** Feature - Presentation (input, overlay, text), Infrastructure (export)
**Branch:** `develop`
**Design:** DD-008 (selection, picking), DD-009 (camera, mouse buttons), DD-012 (layer file format), DD-013 (data guide), DD-014 (levels), ADR-006 §1 (world frame in km)

---

## Overview

Two small map tools that share the left mouse button.

**Measuring.** Measure "as the crow flies" between two points on the map: **drag with the left mouse button** from one point to another, and a line with a label shows the distance in km and in tiles.

- A **left click still selects** a tile; a left **drag** past a few pixels measures instead;
- the measurement **stays on screen** after the button is released, until the next measurement or Escape;
- distances are straight lines in the world frame (the map is flat), from the exact points under the mouse, not tile centres.

**Collecting tiles** (from DD-013): **Shift+click** tiles, or **Shift+drag** across them, to mark them; **C** copies the marked tiles as a `tiles = [...]` list, laid out like the layer files, ready to paste into a record.

- the list goes to the clipboard, to the terminal, and to a file in the dataset's `imports/` folder, so it is never lost if the clipboard fails;
- collecting works on the whole map (L0) only, since L1 values cannot be stored yet (DD-014);
- the collection stays until it is cleared with Shift+C; Escape never clears it.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **Click or drag**: on left button down the screen position and ground point are recorded; once the mouse moves more than `drag_threshold_px` (default 6) with the button held, it is a **measurement**; on release, if it never became one, the tile under the mouse is **selected**. Selection therefore moves from button-down to **button-up** | The standard way to share one button between click and drag; a small threshold absorbs hand jitter. Selecting on release is how most apps behave and is not noticeable. |
| D2 | **What is measured**: the straight-line distance in km between the two ground points (`hypot(dx, dy)` in the world frame), plus the **hex distance** between the tiles under the two ends (ADR-001 cube distance) | km is the real distance; the tile count gives a feel for the grid. Both are cheap. |
| D3 | **Label**: e.g. `412 km · 10 tiles`; whole km from 10 km up, one decimal below (useful at L1, DD-014); text from glossary tags; drawn beside the end point, following it while dragging and when the camera moves | Readable at every level; text through the glossary like all other display text. |
| D4 | **Line**: a straight line from start to end with a dot at each end, drawn like the selection marks (no depth test, in the "fixed" bin above the selection, slots 52–53) in a light colour with a dark edge so it shows on both tiles and the underlay. Colours and width in `display.toml` `[measure]` | Consistent with existing marks; visible at any tile opacity. |
| D5 | **Lifetime**: the measurement stays until a new drag starts or Escape is pressed. Escape clears the measurement first; a second Escape clears the selection. A click (select) leaves the measurement in place | Lets you measure, then click the end tiles to inspect them. |
| D6 | **Where it works**: a drag that starts over the inspector or help panel does nothing; the ends may lie on any ground point, on or off the grid (off-grid ends give km only, no tile count) | Matches picking; measuring to the map edge is still useful. |
| D7 | **Pure core**: `presentation/measure.py` holds the click-or-drag tracker (press, move, release → select / measuring / measured) and the measurement (distance, tiles, label text); `entities/measure_view.py` draws it; `ViewController` routes left-button events | Same split as picking and selection: rules tested, Ursina wiring thin. |
| D8 | **Help panel**: "Left-drag: measure distance" and the two-step Escape | Every mouse command is listed (DD-009). |

### Tile collecting

| # | Decision | Reason |
| --- | --- | --- |
| D9 | **Shift + left button collects**: if Shift is held when the left button goes down, the gesture collects instead of selecting or measuring. A Shift+click **toggles** the tile under the mouse. A Shift+drag **paints**: every tile the mouse passes is changed the same way as the first one, so a drag that starts on an uncollected tile adds and one that starts on a collected tile removes. No drag threshold is needed | One modifier separates collecting from selecting and measuring. Painting makes coastlines and borders quick; taking the action from the first tile is how paint tools usually behave, and it lets one gesture undo another. |
| D10 | **Where**: on the whole map (L0) only. In a patch, Shift+click does nothing. Tiles off the grid, or under the inspector or help panel, are ignored. Descending and ascending keep the collection | L1 tile lists could not be used in any file yet (DD-014). Keeping the collection lets you look closer, come back and go on. |
| D11 | **Marks**: each collected tile gets a light fill and an outline in their own colour (`[collect]` in `display.toml`), drawn like the selection marks: fill in the "fixed" bin's slot 1, under the borders; outline in slot 48, above the borders and below the parent outline (49). They show at every tile opacity | Visible on the tiles and on the underlay, and never confused with the selected tile (which keeps its own colours on top). |
| D12 | **HUD**: while the collection is not empty, the subtitle shows `12 collected`, and `12 collected · copied` after C until the collection changes | The count is the quickest check before copying; "copied" confirms the key worked without a dialog. |
| D13 | **Copy (C)** writes a header comment and the tiles, sorted by q then r, **eight per line** as in layer files: `# 12 tiles from scratch (L0), collected 2026-12-22` then `tiles = [` ... `]`. The tile-line formatting moves from `layer_writer` to a shared data-layer helper, so imports and collecting write identical lists | What you paste matches what the importer writes and the guide shows. The header says where the list came from. |
| D14 | **Where the list goes**: always printed to the terminal and written to `<dataset>/imports/collected_tiles.toml` (replaced on each copy); and sent to the clipboard by running the command in `app.toml` `[clipboard] command` (default `["xclip", "-selection", "clipboard"]`; an empty list skips it). If the command is missing or fails, the terminal says so and the file still has the list | Ursina has no clipboard. `xclip` works here (the app runs under XWayland). A command in settings can be swapped for `wl-copy` or `pbcopy` elsewhere without code. The file is a safe fallback, and `imports/` already holds generated, never-edited output. |
| D15 | **Clear (Shift+C)** empties the collection. Escape does not touch it | A collection can take minutes to build; Escape is pressed often for the selection and measurement. |
| D16 | **Pure core**: `presentation/collect.py` holds `Collection` (tiles, toggle, paint from a first tile, the copied flag) and the HUD text; the D1 tracker gains the Shift gesture; `entities/collection_view.py` draws the marks; `infrastructure/tile_export.py` builds the text, writes the file and runs the clipboard command; `main.py` hands the export to the controller as a callback | Same split as before: rules tested, Ursina and the operating system kept at the edges. The presentation layer does not read files or run commands. |
| D17 | **Help panel**: "Shift+click / drag: collect tiles" and "C / Shift+C: copy / clear collected"; keys `copy_collected = "c"` and `clear_collected = "shift+c"` in `display.toml` | Every command is listed and rebindable (DD-009). |

## Modules

| Module | Contents |
| --- | --- |
| `presentation/measure.py` (pure) | `DragTracker`, `Measurement` (`distance_km`, `tiles`), `measure_label` |
| `presentation/entities/measure_view.py` | Line, end dots, label |
| `presentation/controllers/view_controller.py` | Left button down / up and mouse moves routed through the tracker; Escape order |
| `presentation/style.py`, `display.toml`, `display_config.py` | `MeasureSettings`: `drag_threshold_px`, colours, line width |
| `help_content.py`, glossary | Help entries, label text, HUD collected text |
| `presentation/collect.py` (pure) | `Collection`, collected HUD text |
| `presentation/entities/collection_view.py` | Fill and outline of collected tiles |
| `data/repositories/toml_text.py` (new) | `tile_lines(tiles)`: eight per line, shared with `layer_writer` |
| `infrastructure/tile_export.py`, `app.toml`, `app_config.py` | Export text, file, clipboard command (`[clipboard]`) |

## Tasks

- [x] `DragTracker` with tests: click without movement selects; movement below the threshold still selects; movement past it measures; release ends the drag.
- [x] `Measurement` and label with tests: km by Pythagoras, tile distance, off-grid ends, rounding below and above 10 km.
- [x] Settings in `display.toml` with loader checks and tests; help and glossary entries.
- [x] `MeasureView` and controller wiring; selection on release; Escape order; checked by running the app (measure Byenung to Beshquahoek and against the map's 250 km scale bar).
- [x] Tracker with Shift: click toggles, drag paints with the first tile's action, Shift gestures never select or measure.
- [x] `Collection` with tests: toggle, paint add and remove, copied flag reset on change, HUD text; ignored in patches.
- [x] `tile_lines` moved to the data layer with tests; `layer_writer` output unchanged (re-import gives identical files).
- [x] `tile_export` with tests: header and layout, file replaced, clipboard command run with the text, missing or failing command reported, empty command skipped.
- [x] `[collect]` and keys in `display.toml`, `[clipboard]` in `app.toml`, with loader checks and tests; help and glossary entries.
- [x] `CollectionView` and wiring; checked by running the app: collect a stretch of coast by Shift+drag, copy, paste into a layer file in VS Code, and `saskan-check-data` passes.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules.
- [x] Docs: roadmap, CLAUDE.md, READMEs, data guide (section 5 "Finding tiles" and the key table); this document → Done with an outcome section.

## Out of scope

- Paths with several legs, or travel time from movement rates (`km_per_day`, later with roads)
- Snapping ends to tile centres
- Measuring areas
- Keeping several measurements at once
- Collecting at L1 or finer (until L1 values can be stored)
- Collecting by shape (rings, blocks, flood fill) or from a layer's values; saving collections between runs
- Writing collected tiles straight into a layer file (that is the dataset editor's job, on the Later list)

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- A left click selects as before; a left drag draws a line with a km and tile label; the scale bar on the underlay measures about 250 km.
- Escape clears the measurement, then the selection, and never the collection.
- Shift+click and Shift+drag mark and unmark tiles; C puts the list on the clipboard, in the terminal and in `imports/collected_tiles.toml`; the pasted list passes `saskan-check-data` in a layer file.

## Outcome

- 645 tests pass (621 before the new test files): the drag tracker (click, jitter under the threshold, drag, Shift), measurements (km, tile distance, off-grid ends, label rounding and plurals), the collection (toggle, paint add and remove, the copied flag, sort order, HUD text), `tile_lines`, the export text, file and clipboard command (run, missing, failing, timing out, skipped), the `[clipboard]`, `[measure]` and `[collect]` settings, the help lines and the HUD note. `measure.py`, `collect.py`, `toml_text.py`, `tile_export.py` and `app_config.py` are at 100% coverage. black, mypy (strict), pylint (10.00) and doctests are clean.
- **Re-import unchanged**: after `tile_lines` moved to the data layer, `saskan-import-land-water` rewrote the scratch layer files byte for byte.
- **Checked in the app** with a scripted run on the scratch dataset (mouse positions fed in): a click selects on release; a drag from (0, 0) to (300, 400) km draws the line and "500 km · 14 tiles" and keeps the selection; the first Escape clears the measurement, the second the selection. Shift+click and a Shift+drag over six tiles give "7 collected"; a Shift+drag starting on a collected tile removes two ("5 collected"). C writes `imports/collected_tiles.toml`, prints the list and runs the clipboard command; the HUD reads "5 collected, copied". Escape keeps the collection. In an L1 patch the marks are hidden, Shift+click is ignored, and measuring gives "14 km · 8 tiles" in 2 km tiles. Shift+C clears. The copied list, pasted as a record into a test-bed layer file, passes `saskan-check-data`.
- **Scale bar**: not measured by eye. A measurement is the straight-line distance in the world frame, and the underlay's scale (0.641 km/px) was measured from that same 250 km bar in DD-010, so the two agree by construction.

Changes from the plan:

- **D3, label**: drawn on a solid background in the `[measure.edge]` colour, in front of the inspector and help panels. Ursina sizes a text background only when it is made, so the view remakes it when the text changes.
- **D12, HUD**: "12 collected, copied" (a comma, since the subtitle already uses "·" between its parts).
- **D16, names**: the collection is `TileCollection`, so it doesn't read as a Python collection type.
- **D6 and D10, panels**: presses over the inspector or help panel are ignored for all three gestures, so a drag that starts on a panel neither measures nor collects.
