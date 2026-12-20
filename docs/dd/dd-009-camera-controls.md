# DD-009: Camera Controls

**Status:** Done — 20-Dec-2026
**Type:** Feature - Presentation, Infrastructure (config)
**Branch:** `develop`
**Design:** ADR-002 (pure presentation rules, thin Ursina modules), DD-006 D9 (fitted top-down start), DD-008 D1 (picking by ray)

---

## Overview

Move around the map instead of only seeing it whole:

- **zoom** with the mouse wheel, toward the point under the cursor;
- **pan** by dragging the map with the right mouse button, or with the arrow keys;
- **rotate** the view around the point at the screen's centre, and **tilt** it away from straight down, by dragging with the middle mouse button or with keys;
- a **reset** key returns to the fitted top-down view, north up;
- a small **north arrow** shows which way north is once the view is rotated;
- a **help panel** (bottom right) lists every key and mouse command; `h` shows and hides it.

Selection, hover and the inspector (DD-008) keep working at any zoom, angle or tilt: picking already casts a ray from the camera onto the map plane.

## Decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | **Orbit camera state** held in a pure, frozen `CameraState(target, distance_km, heading_deg, tilt_deg)`: the ground point looked at, the distance from it, the compass heading of the view (0 = north up) and the tilt away from straight down (0 = straight down). `pose()` gives the scene position and Ursina rotation | One small model covers pan, zoom, rotate and tilt, and is fully testable without Ursina. The DD-006 start view is the state with heading 0 and tilt 0. |
| D2 | **Zoom toward the cursor**: each wheel notch scales the distance by `zoom_step` and scales the target about the ground point under the cursor by the same factor, so that point stays under the cursor. Keys zoom about the screen centre | Scaling the whole camera about a ground point keeps that point on the same screen ray, exactly, at any tilt. It is how map apps behave. |
| D3 | **Pan by grabbing**: while the right button is held, the target moves so that the ground point first grabbed stays under the cursor. Arrow keys pan in screen directions (up = away from the viewer), at a speed proportional to distance | Grabbing feels direct at every zoom; key speed scaled by distance feels the same at every zoom. The left button stays for selection (DD-008 D2), so a click is never mistaken for a drag. |
| D4 | **Rotate and tilt around the target**: middle-drag turns the heading (horizontal motion) and the tilt (vertical motion); keys do the same at a fixed rate | Rotating about the point being looked at keeps it in view after panning. The roadmap's "around grid center" is the same thing at the start, when the target is the grid centre. |
| D5 | **Limits**: distance between `min_distance_km` and `max_distance` × the fitted distance; tilt between 0 and `max_tilt_deg` (default 60); the target stays inside the padded extent | Stops the camera passing through the map, flying off into empty space, or tilting to the horizon where the ground plane runs out. |
| D6 | **Reset** (`home` by default) returns to the fitted view: centre target, fitted distance, heading 0, tilt 0 | One key out of any confusion. |
| D7 | **North arrow**: a small arrow and "N", bottom left in the UI, turned by the heading; hidden when heading is 0 | Once rotated, north up is no longer a given. |
| D8 | **Clip planes** follow the distance (near ≈ distance / 100, far ≈ distance × 10) | A fixed far plane would cut off the map at full extent (2,741 tiles); a fixed near plane would cut it when zoomed in. |
| D9 | Lines stay as in DD-007/008: no depth test, ordered by slot, line thickness in pixels | The map is still flat, so drawing without depth test stays correct when tilted. This changes when elevation becomes tile height (Later). |
| D10 | `display.toml`: `[camera]` (`zoom_step`, `min_distance_km`, `max_distance`, `max_tilt_deg`, `pan_speed`, `rotate_speed_deg`, `drag_rotate_deg`), and `[keys]` `pan_up`, `pan_down`, `pan_left`, `pan_right`, `zoom_in`, `zoom_out`, `rotate_left`, `rotate_right`, `tilt_up`, `tilt_down`, `reset_view`, `toggle_help`; `[view] show_help` | All tuning and bindings are configurable. |
| D11 | **Help panel**, bottom right: one line per command, key text then action, built from the bindings in `display.toml` (so it is always right after a rebinding) plus the fixed mouse commands (click select, right-drag pan, middle-drag rotate and tilt, wheel zoom). `toggle_help` (`h`) shows and hides it; while hidden a faint "H: keys" hint stays in its corner. `[view] show_help` sets whether it starts shown (default true) | New users see the controls at once; experienced ones hide them. The north arrow takes the bottom left, the HUD the top left and the inspector the top right. |
| D12 | Help text from the glossary: action labels `ui.help.<action>` and mouse labels `ui.help.mouse_*`; key names shown through `key.<part>` for each part of a binding (`key.control = "Ctrl"`, `key.up_arrow = "↑"`, …), falling back to the part itself (`]`, `b`) | Display text lives in the glossary (ADR-005 amendment); key names read naturally ("Ctrl+W", "Shift+Tab"). |

Default keys: arrows pan; `=` / `-` zoom; `q` / `e` rotate; `r` / `f` tilt; `home` resets; `h` toggles help. None clash with the existing keys (Tab, `[` `]`, `b`, Escape, Ctrl+W).

## Modules

| Module | Ursina? | Contents |
| --- | --- | --- |
| `presentation/camera_state.py` | no | `CameraState` with `fitted(area, fov, aspect, margin)`, `forward()`, `pose()`, `zoom_about(point, factor, limits)`, `pan(right_km, up_km, limits)` (screen-aligned), `grab(grabbed, under_cursor, limits)`, `moved`, `rotated(deg)`, `tilted(deg, limits)`, `clamped(limits)`; `CameraLimits`, `camera_limits(settings, fitted, area)` |
| `presentation/scene.py` | no | `camera_height` stays; `fitted` uses it |
| `presentation/style.py` | no | `CameraSettings`; `Action` enum; `KeySettings` as an action → key mapping |
| `presentation/camera/top_down.py` → `presentation/camera/map_camera.py` | yes | `apply_camera(state)` (position, rotation, clip planes); `mouse_ray()` and `ground_under_mouse()`, shared by picking, zoom and grab |
| `presentation/entities/north_arrow.py` | yes | `NorthArrow.show(heading_deg)` |
| `presentation/help_content.py` | no | `HelpWriter(glossary).content(keys) -> HelpContent` (lines of key text and action label, mouse lines last); `key_text(binding)` |
| `presentation/entities/help_panel.py` | yes | `HelpPanel.show(content)`, `toggle()`; the hint while hidden |
| `presentation/controllers/camera_controller.py` | yes | Wheel, right-drag, middle-drag and held keys each frame; calls the pure state and `MapCamera` |
| `presentation/controllers/view_controller.py` | yes | Its mouse ray moves to a shared helper so both controllers use it |
| `infrastructure/config/display_config.py` | no | Reads `[camera]` and the new keys |

A separate `CameraController` keeps `ViewController` (layer, day, selection) from growing; both read the mouse ray from one helper.

## Tasks

- [x] `camera_state.py` with tests: `pose` at heading 0 / tilt 0 matches today's top-down view; zoom about a point keeps it on the same screen ray (property test with hypothesis); grab keeps the grabbed point under the cursor; screen-aligned pan turns with heading; limits clamp distance, tilt and target; `fitted` equals the DD-006 start.
- [x] `help_content.py` with tests: every binding listed in order, key text for modifiers and arrows ("Ctrl+W", "Shift+Tab"), fallback for unknown parts, a rebinding shows the new key, an empty glossary shows tags; glossary entries.
- [x] `CameraSettings`, keys, `show_help`, `display.toml`, loader checks, with tests.
- [x] `MapCamera`, `NorthArrow`, `HelpPanel`, `CameraController`; `toggle_help` in `ViewController`; shared mouse-ray helper; `main.py` wiring.
- [x] black, mypy (strict), pylint 10.00; 100% coverage of the pure modules.
- [x] Docs: roadmap, CLAUDE.md (Rendering Notes: camera no longer fixed), READMEs; this document → Done with an outcome section.

## Out of scope

- Following window resizes with a new fit (the reset key refits to the current window)
- Smooth animated transitions (reset jumps)
- Minimap; saving and restoring views
- Elevation as tile height and depth-tested lines (Later)
- Touch and trackpad gestures beyond what Ursina reports as wheel and mouse buttons

## Acceptance criteria

- All tasks checked; full test suite passes; linters clean.
- In the app: the wheel zooms toward the cursor; right-drag moves the map with the mouse; middle-drag and `q` / `e` / `r` / `f` rotate and tilt; arrows and `=` / `-` pan and zoom; `home` restores the start view.
- The camera never passes through the map, tilts past the limit, or leaves the map behind.
- The help panel lists every command with its current key; `h` hides it (leaving the hint) and shows it again.
- Hover, click selection and the inspector still pick the right tile when zoomed, rotated and tilted (checked by the DD-008 round-trip script at several camera states).
- Breaking any new `display.toml` check gives a clear error naming the file.

## Outcome

- 510 tests pass (481 before, 29 new). `camera_state.py`, `help_content.py`, the new `KeySettings` and the config loader are at 100% coverage. The Ursina modules and `main.py` are checked by running the app. black, mypy (strict), pylint (10.00) and the doctests are clean.
- A scripted onscreen check:
  - **picking:** the DD-008 round trip picks every visible tile back at the start view and at zoomed, rotated and tilted (45°, heading 200°) states, with no mismatches;
  - **wheel zoom:** the point under the cursor moves by 0.00002 km;
  - **right-drag:** the grabbed point stays under the cursor to 0.000001 km;
  - **held keys:** rotate, tilt and pan, and tilt stops at 60°;
  - **reset and help:** `home` restores the start view and hides the north arrow; `h` swaps the help panel for its hint.
- Screenshots show the help panel, the hint, the north arrow, and the tilted, rotated map with borders, hatching and the inspector.

Changes from the draft, all small:

- **`KeySettings` is a mapping from an `Action` enum to keys.** Nineteen named fields would pass pylint's eight-attribute limit. The mapping also lets the loader reject a missing key, or two actions sharing a key, and lets the help panel and controllers work by action.
- **Claim hatching settings moved into `BorderSettings`** (`borders.claims`), because the two toggle together and `DisplaySettings` would otherwise exceed eight attributes. The `[claims]` table in `display.toml` is unchanged.
- **Help lines group related keys:** "Tab / Shift+Tab: Next / previous layer", "Up / Down / Left / Right: Pan". This gives 11 key lines plus 4 mouse lines instead of 19 + 4.
- **Arrow keys are shown as words** ("Up", "Down", "Left", "Right"): Ursina's default font has no arrow glyphs.
- **Hover and clicks over the help panel are ignored,** as over the inspector panel (DD-008), since it covers part of the map.
- **`[camera] zoom_speed`** (wheel notches per second while a zoom key is held) was added; the draft did not say how fast held zoom keys act.
- **The north arrow has a dark disc behind it**, so it shows over light tiles.
- No separate `MapCamera` entity: `apply_camera(state)` is a function, and `start_camera` in `main.py` builds the fitted state, the limits and the `CameraController`.
- Rotating right turns the view clockwise (the heading grows); tilting up leans toward the horizon; a middle-drag upward tilts up.
