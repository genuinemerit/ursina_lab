# DD-007: Derived Polity Borders

**Status:** Done — 20-Dec-2026
**Type:** Feature - Domain, Presentation, Infrastructure (config)
**Branch:** `develop`
**Design:** ADR-008 §1 (borders are derived; loose polities have soft edges; claims can be hatched), ADR-005 §3 (edges)

---

## Overview

Draw political borders on top of whichever layer is showing:

- a line on every tile edge where the resolved polity changes, weighted by level: **land**, **region**, **province**;
- softer lines where a `loose` polity is on either side;
- **hatching** over tiles that someone claims;
- a key to show or hide this overlay, and **Ctrl+W** to quit.

Borders are worked out from the `polity` layer and the membership links for the day shown, and redrawn when the day changes. Nothing is stored.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | An edge's border level is the **highest level at which the two tiles differ**. Each tile's land, region and province come from `polity_at` (DD-005) and are compared as sets. Lands differ → land border; same land, regions differ → region border; same land and region, provinces differ → province border; all equal → no border | One rule covers every case: a Komikol province has no region, so two Komikol provinces meet at a province border; a Krunkinotto tile has no province, so it meets Komikol at a land border; unclaimed tiles (`"none"`) have nothing at any level, so they meet any polity at a land border. |
| D2 | Borders are drawn only between **two tiles that both have a polity value** (`"none"` counts). Edges to a tile with no record (sea, unmapped land) or outside the drawn tiles get no line | Coastlines are geography, derived from `surface` later; a frontier line along every coast would hide them. |
| D3 | A border is **loose** if the polity on either side at the border's level has `boundary = "loose"`. Loose borders are drawn as the same line at **lower opacity** (`loose_alpha`) | ADR-008's "soft edges". Dashes already mean "province", so softness uses opacity. |
| D4 | Line style **by level**, each configurable: land heavy solid, region medium solid, province thin **dashed** (dash and gap in km). One colour per level | Matches the Saskan map's frontier, solid and dashed lines. Per-land colours are ambiguous on a frontier between two lands and can come later. |
| D5 | **Hatching**: tiles with a non-empty `claims` value on the day get parallel lines at 45°, from one world-wide family (`x_km − y_km = k × spacing`), cut to each hex. One configurable colour | Lines from a single family run on unbroken across neighbouring tiles. As line meshes they need no texture and stay crisp at any zoom. Who claims what is the tile inspector's job (DD-008). |
| D6 | The domain finds borders (`domain/services/borders.py`); presentation turns edges into line geometry (`scene.py`) and draws it (`BorderView`) | Borders are map knowledge that the inspector and the game will want too; only the drawing is presentation. |
| D7 | The overlay is rebuilt **when the day changes**, not when the layer changes. One line mesh per line kind (land, region, province, each firm or loose, and hatching), since Ursina sets thickness per mesh. Draw order: tiles, outlines, hatching, province, region, land | At most seven small meshes. Heavier lines on top keep the frontier readable where lines meet. |
| D8 | Keys: **`b`** shows and hides borders and hatching together (on at start); **Ctrl+W** (`control+w`) quits. Both are in `display.toml` | The overlay can hide the layer underneath. Ctrl+W is the usual close shortcut and leaves single letters free for camera controls (DD-009). |

## Test-bed results

| Edge | Day 999 | Day 1000 |
| --- | --- | --- |
| Kahilaqor – Kahilabeq | province | region, loose (Kahila Lands) |
| Kahilaqor – test Fatunik | region, loose (Kahila Lands) | province |
| Kahilakol – West Komikols | land | land |
| East Komikols – West Komikols | province | province |
| East Komikols – Krunkinotto | land, loose (Krunkinotto) | land, loose |
| Western mountains (`"none"`) – Kahilabeq | land | land |
| Any tile – sea | none | none |

Hatching covers Kahilaqor's 9 tiles from day 1000 and nothing before.

## `display.toml` additions

```toml
[keys]
toggle_borders = "b"
quit = "control+w"

[borders]
loose_alpha = 0.45            # opacity factor for loose borders

[borders.land]
color = "#7a1f1f"
thickness = 4.0               # pixels

[borders.region]
color = "#2a2a2a"
thickness = 2.5

[borders.province]
color = "#2a2a2a"
thickness = 1.5
dash_km = 5.0                 # optional: dashed if present
gap_km = 3.0

[claims]
color = "#7a1f1fb0"
thickness = 1.0
spacing_km = 6.0
```

Checks, each naming the file and field: colours well formed; thickness, `dash_km`, `gap_km` and `spacing_km` positive; `dash_km` and `gap_km` given together; `loose_alpha` in (0, 1].

## Modules

| Module | Ursina? | Contents |
| --- | --- | --- |
| `domain/services/borders.py` | no | `Border(level, loose)`; `borders_on_day(dataset, tiles, day) -> dict[Edge, Border]`; `claimed_on_day(dataset, tiles, day) -> tuple[HexCoord, ...]` |
| `presentation/scene.py` | no | `edge_mesh(spec, edges, dash=None)` (a dash is `(dash_km, gap_km)`, restarting at each edge's first corner); `hatch_mesh(spec, tiles, spacing_km)` |
| `presentation/style.py` | no | `BorderStyle(color, thickness, dash)`, `BorderSettings(land, region, province, loose_alpha)`, `ClaimStyle(color, thickness, spacing_km)`; `KeySettings.toggle_borders`, `.quit` |
| `presentation/frame.py` | no | `FrameBuilder.overlay(state) -> Overlay`: a list of line groups, each with its mesh data, colour and thickness, in draw order |
| `presentation/entities/border_view.py` | yes | `BorderView`: `show(overlay)`, `toggle()` |
| `presentation/controllers/view_controller.py` | yes | Rebuilds the overlay when the day changes; `b` toggles; Ctrl+W quits |
| `infrastructure/config/display_config.py` | no | Reads `[borders]`, `[claims]` and the new keys |

## Tasks

- [x] `borders.py` with tests: every row of the test-bed table on both days, sets with several parents, the `"none"` and no-record cases, loose on either side.
- [x] `edge_mesh` (solid and dashed: piece count and lengths, gaps at the right places) and `hatch_mesh` (lines inside each hex, on the global 45° family, meeting at shared edges) with tests.
- [x] Styles, `display.toml` and loader checks, with tests.
- [x] `FrameBuilder.overlay` with tests; `BorderView` and controller changes.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules.
- [x] Docs: ADR-008 note (D1–D3: level rule, no borders on coasts, loose as lower opacity); CLAUDE.md, roadmap, READMEs; this document → Done with an outcome section.

## Out of scope

- Coastlines and other geographic lines (from `surface`, later)
- Per-land frontier colours; claimant colours on hatching (D4, D5)
- Smoothed or curved borders (ADR-005 §4: drawn shapes are derived and may be smoothed later)
- Border legend in the HUD; per-tile claim details (DD-008 inspector)

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- The app shows the test bed's borders over every layer, with the levels and softness in the table above. Stepping from day 900 to 1000 moves the Kahila Lands region border around Kahilaqor and starts its hatching.
- `b` hides and shows the overlay; Ctrl+W closes the app.
- Breaking any new `display.toml` check gives a clear error naming the file.

## Outcome

- 448 tests pass (414 before, 34 new). `borders.py`, the geometry, the overlay builder and the config loader are at 100% coverage. `BorderView`, the controller and `main.py` are checked by running the app. black, mypy (strict), pylint (10.00) and the doctests are clean.
- Every row of the test-bed table holds in tests, and was cross-checked against the data before drafting. Screenshots of days 999 and 1000 show the expected lines. Scripted key presses confirm that `b` hides and shows the overlay and that Ctrl+W calls quit.

Changes from the draft, all small:

- **Default styles changed after looking at the screenshots.** With dark tile outlines, region and province lines were hard to see. The tile outline is now faint (`#00000040`, 1 px). Borders: land `#8b1a1a` 5 px; region `#141414` 3 px; province `#141414` 2 px, dashed 6 km / 4 km (three dashes per 23 km edge); `loose_alpha` 0.5. Ursina's line thickness was measured and is honoured.
- `LineStyle(color, thickness, dash)` serves borders and hatching alike, and any line may be dashed. `ClaimStyle` holds a `LineStyle` plus `spacing_km`.
- `FrameBuilder.overlay(day)` returns the line groups (`LineGroup`) directly; there is no separate `Overlay` type. Edges are sorted, so meshes are the same on every run.
- Lines are ordered by slot in Panda3D's "fixed" bin: tile outline 0, then the overlay groups (hatching, province, region, land; loose before firm at each level).
- Province borders at 2 px are subtle on diagonal edges at the default zoom; `display.toml` can make them heavier.

