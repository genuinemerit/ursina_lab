# DD-015: Distance Measuring

**Status:** Draft — 20-Dec-2026
**Type:** Feature - Presentation (input, overlay, text)
**Branch:** `develop`
**Design:** DD-008 (selection, picking), DD-009 (camera, mouse buttons), ADR-006 §1 (world frame in km)

---

## Overview

Measure "as the crow flies" between two points on the map: **drag with the left mouse button** from one point to another, and a line with a label shows the distance in km and in tiles.

- A **left click still selects** a tile; a left **drag** past a few pixels measures instead;
- the measurement **stays on screen** after the button is released, until the next measurement or Escape;
- distances are straight lines in the world frame (the map is flat), from the exact points under the mouse, not tile centres.

**Collecting tiles by clicking** joins this DD (from DD-013): mark tiles on the map and get them as a `tiles = [...]` list to paste into a layer file. It is not designed yet; its decisions are added here before this DD is approved. Other small map tools found before then may join too.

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

## Modules

| Module | Contents |
| --- | --- |
| `presentation/measure.py` (pure) | `DragTracker`, `Measurement` (`distance_km`, `tiles`), `measure_label` |
| `presentation/entities/measure_view.py` | Line, end dots, label |
| `presentation/controllers/view_controller.py` | Left button down / up and mouse moves routed through the tracker; Escape order |
| `presentation/style.py`, `display.toml`, `display_config.py` | `MeasureSettings`: `drag_threshold_px`, colours, line width |
| `help_content.py`, glossary | Help entries, label text |

## Tasks

- [ ] `DragTracker` with tests: click without movement selects; movement below the threshold still selects; movement past it measures; release ends the drag.
- [ ] `Measurement` and label with tests: km by Pythagoras, tile distance, off-grid ends, rounding below and above 10 km.
- [ ] Settings in `display.toml` with loader checks and tests; help and glossary entries.
- [ ] `MeasureView` and controller wiring; selection on release; Escape order; checked by running the app (measure Byenung to Beshquahoek and against the map's 250 km scale bar).
- [ ] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules.
- [ ] Docs: roadmap, CLAUDE.md, READMEs; this document → Done with an outcome section.

## Out of scope

- Paths with several legs, or travel time from movement rates (`km_per_day`, later with roads)
- Snapping ends to tile centres
- Measuring areas
- Keeping several measurements at once

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- A left click selects as before; a left drag draws a line with a km and tile label; the scale bar on the underlay measures about 250 km.
- Escape clears the measurement, then the selection.
