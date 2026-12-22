"""Tests for display.toml and its loader."""

from pathlib import Path

import pytest

from saskan_grid.domain.models import (
    Registry,
    WorldPoint,
)
from saskan_grid.infrastructure.config import load_display_settings
from saskan_grid.infrastructure.map_data import load_configured_map
from saskan_grid.presentation.style import Action, DisplaySettings

from ..shared import CLAIMS, ELEVATION, LANDFORM, POLITY

REGISTRY = Registry(
    {
        "landform": LANDFORM,
        "elevation_m": ELEVATION,
        "polity": POLITY,
        "claims": CLAIMS,
    }
)
LAYERS = ("landform", "elevation_m", "polity", "claims")

DISPLAY = """
[view]
layer = "landform"
day = 0
day_step = 100
legend_max = 12
fit_margin = 1.1
show_help = false

[window]
show_fps = false

[keys]
next_layer = "tab"
previous_layer = "shift+tab"
day_forward = "]"
day_back = "["
pan_up = "up arrow"
pan_down = "down arrow"
pan_left = "left arrow"
pan_right = "right arrow"
zoom_in = "="
zoom_out = "-"
rotate_left = "q"
rotate_right = "e"
tilt_up = "r"
tilt_down = "f"
reset_view = "home"
descend = "page down"
ascend = "page up"
cycle_tile_opacity = "u"
toggle_borders = "b"
clear_selection = "escape"
copy_collected = "c"
clear_collected = "shift+c"
toggle_help = "h"
quit = "control+w"

[colors]
background = "#2b2b2b"
outline = "#1a1a1a80"
no_data = "#555555"
outline_thickness = 1.5

[borders]
loose_alpha = 0.5

[borders.land]
color = "#7a1f1f"
thickness = 4.0

[borders.region]
color = "#2a2a2a"
thickness = 2.5

[borders.province]
color = "#2a2a2a"
thickness = 1.5
dash_km = 5.0
gap_km = 3.0

[claims]
color = "#7a1f1fb0"
thickness = 1.0
spacing_km = 6.0

[underlay]
tile_opacity_steps = [1.0, 0.5, 0]

[camera]
zoom_step = 1.2
zoom_speed = 8.0
min_distance_km = 60.0
max_distance = 2.0
max_tilt_deg = 60.0
pan_speed = 0.8
rotate_speed_deg = 60.0
drag_rotate_deg = 180.0

[selection]
color = "#ffd84a"
thickness = 4.0
fill = "#ffffff30"

[selection.hover]
color = "#ffffffb0"
thickness = 2.0

[levels]
context_opacity = 0.35
view_widths = 3.0
min_distance_km = 5.0

[levels.parent_outline]
color = "#ffffffe6"
thickness = 3.0

[measure]
drag_threshold_px = 6.0
dot_size = 0.012
text_scale = 0.9

[measure.line]
color = "#fff7d6"
thickness = 3.0

[measure.edge]
color = "#1a1a1acc"
thickness = 6.0

[collect]
fill = "#ff8c1a40"

[collect.outline]
color = "#ff8c1a"
thickness = 2.5

[inspector]
width = 0.6
text_scale = 0.8
origin_x_km = -987.6
origin_y_km = 740.7

[layers.landform]
hills = "#a9b97a"

[layers.elevation_m]
low = "#000000"
high = "#ffffff"

[layers.polity]
none = "#6b6b6b"
"province.kahilaqor" = "#ff0000"

[layers.claims]
"region.kahila_lands" = "#00ff00"
"""


def load(tmp_path: Path, text: str = DISPLAY) -> DisplaySettings:
    """Write and load a display file."""
    path = tmp_path / "display.toml"
    path.write_text(text, encoding="utf-8")
    return load_display_settings(REGISTRY, LAYERS, path)


class TestDisplaySettings:
    """Loading display.toml."""

    def test_loads(self, tmp_path: Path) -> None:
        """Every section is read, colours parsed."""
        settings = load(tmp_path)
        assert settings.view.layer == "landform"
        assert settings.view.day_step == 100
        assert settings.keys[Action.PREVIOUS_LAYER] == "shift+tab"
        assert settings.palette.outline[3] == pytest.approx(128 / 255)
        assert settings.style("polity").colors["province.kahilaqor"] == (
            1.0,
            0.0,
            0.0,
            1.0,
        )
        assert settings.style("elevation_m").high == (1.0, 1.0, 1.0, 1.0)
        assert not settings.style("surface").colors
        assert settings.keys[Action.QUIT] == "control+w"
        assert settings.borders.province.dash == (5.0, 3.0)
        assert settings.borders.land.dash is None
        assert settings.borders.claims.spacing_km == 6.0
        assert settings.borders.claims.line.color[3] == pytest.approx(0xB0 / 255)
        assert not settings.view.show_fps
        assert settings.keys[Action.CLEAR_SELECTION] == "escape"
        assert settings.keys.action("up arrow") is Action.PAN_UP
        assert not settings.view.show_help
        assert settings.camera.max_tilt_deg == 60.0
        assert settings.view.tile_opacity_steps == (1.0, 0.5, 0.0)
        assert settings.selection.outline.thickness == 4.0
        assert settings.selection.fill[3] == pytest.approx(0x30 / 255)
        assert settings.selection.hover.thickness == 2.0
        assert settings.inspector.width == 0.6
        assert settings.inspector.origin == WorldPoint(-987.6, 740.7)
        assert settings.keys[Action.DESCEND] == "page down"
        assert settings.keys[Action.ASCEND] == "page up"
        assert settings.levels.context_opacity == 0.35
        assert settings.levels.view_widths == 3.0
        assert settings.levels.min_distance_km == 5.0
        assert settings.levels.parent_outline.thickness == 3.0
        assert settings.measure.drag_threshold_px == 6.0
        assert settings.measure.edge.thickness == 6.0
        assert settings.measure.dot_size == 0.012
        assert settings.collect.fill[3] == pytest.approx(0x40 / 255)
        assert settings.collect.outline.thickness == 2.5
        assert settings.keys[Action.COPY_COLLECTED] == "c"
        assert settings.keys[Action.CLEAR_COLLECTED] == "shift+c"

    def test_window_shape(self, tmp_path: Path) -> None:
        """[window] must be a table."""
        text = "window = 3\n" + DISPLAY.replace("[window]\nshow_fps = false\n", "")
        with pytest.raises(ValueError, match=r"\[window\] must be a table"):
            load(tmp_path, text)

    def test_fps_default(self, tmp_path: Path) -> None:
        """Without a [window] table the frame-rate counter is shown."""
        assert load(
            tmp_path, DISPLAY.replace("[window]\nshow_fps = false\n", "")
        ).view.show_fps

    def test_start_layer_fallback(self, tmp_path: Path) -> None:
        """A start layer the dataset lacks gives way to its first layer (D3)."""
        path = tmp_path / "display.toml"
        path.write_text(DISPLAY, encoding="utf-8")
        settings = load_display_settings(REGISTRY, ("claims", "polity"), path)
        assert settings.view.layer == "polity"
        with pytest.raises(ValueError, match="the dataset has no layers to show"):
            load_display_settings(REGISTRY, (), path)

    def test_packaged(self) -> None:
        """The shipped display.toml fits the test bed."""
        world = load_configured_map(dataset="testbed")
        settings = load_display_settings(world.registry, world.dataset.layers)
        assert settings.view.layer in world.dataset.layers
        assert set(settings.styles) <= set(world.registry.layers)

    def test_no_layers_table(self, tmp_path: Path) -> None:
        """Layer styles are optional."""
        text = DISPLAY[: DISPLAY.index("[layers.landform]")]
        assert not load(tmp_path, text).styles

    @pytest.mark.parametrize(
        ("old", "new", "message"),
        [
            ("[keys]", "[key]", r"no \[keys\] table"),
            ("day = 0", "day = 0.5", r"\[view\] day must be a whole number"),
            ("day_step = 100", "day_step = 0", "day_step must be positive"),
            ("legend_max = 12", "legend_max = -1", "legend_max must be positive"),
            ("fit_margin = 1.1", "fit_margin = 0.9", "at least 1"),
            ('next_layer = "tab"', "next_layer = 1", r"\[keys\] next_layer"),
            ('no_data = "#555555"', 'no_data = "555555"', r"\[colors\] no_data: "),
            ('no_data = "#555555"', 'no_data = "#55555g"', "non-hex digit"),
            ("outline_thickness = 1.5", "outline_thickness = 0", "must be positive"),
            ("[layers.landform]", "[layers.biome]", "'biome' is not in the registry"),
            ('hills = "#a9b97a"', 'mesa = "#a9b97a"', "not a value of layer landform"),
            ('low = "#000000"\n', "", "exactly low and high"),
            (
                '"province.kahilaqor" = "#ff0000"',
                'province.kahilaqor = "#ff0000"',
                "quote ids that contain dots",
            ),
            (
                '"region.kahila_lands" = "#00ff00"',
                'none = "#00ff00"',
                "'none' is not a polities id",
            ),
            ('none = "#6b6b6b"', 'none = "red"', r"\[layers\.polity\] none: colour"),
            ("[claims]", "[claim]", r"no \[claims\] table"),
            ("[borders.region]", "[borders.regions]", r"no \[borders\.region\] table"),
            ("gap_km = 3.0\n", "", r"\[borders\.province\] needs dash_km and gap_km"),
            ("dash_km = 5.0", "dash_km = -5.0", "dash_km must be positive"),
            (
                "loose_alpha = 0.5",
                "loose_alpha = 0",
                r"loose_alpha must be in \(0, 1\]",
            ),
            (
                "loose_alpha = 0.5",
                "loose_alpha = 1.5",
                r"loose_alpha must be in \(0, 1\]",
            ),
            ("spacing_km = 6.0", "spacing_km = 0", "spacing_km must be positive"),
            ('quit = "control+w"', "quit = 3", r"\[keys\] quit"),
            ("show_fps = false", "show_fps = 1", "show_fps must be true or false"),
            ("[selection.hover]", "[selection.hovered]", r"no \[selection\.hover\]"),
            ('fill = "#ffffff30"', 'fill = "white"', r"\[selection\] fill: "),
            ("width = 0.6", "width = 0", "width must be positive"),
            (
                "origin_y_km = 740.7",
                "origin_y = 740.7",
                r"\[inspector\] is missing origin_y_km",
            ),
            ("[inspector]", "[inspect]", r"no \[inspector\] table"),
            (
                'quit = "control+w"',
                'quit = "b"',
                "toggle_borders and quit share the key 'b'",
            ),
            ('toggle_help = "h"\n', "", r"\[keys\] is missing toggle_help"),
            (
                "show_help = false",
                "show_help = 0",
                r"\[view\] show_help must be true or false",
            ),
            ("[camera]", "[cam]", r"no \[camera\] table"),
            (
                "[levels]\ncontext_opacity = 0.35\n",
                "[levels]\n",
                r"\[levels\] is missing context_opacity",
            ),
            (
                "context_opacity = 0.35",
                "context_opacity = 1.5",
                r"\[levels\] context_opacity must be from 0 to 1",
            ),
            ("view_widths = 3.0", "view_widths = 0", r"\[levels\] view_widths"),
            (
                "drag_threshold_px = 6.0",
                "drag_threshold_px = -1",
                r"\[measure\] drag_threshold_px must be positive",
            ),
            ("[measure.edge]", "[measure.under]", r"no \[measure\.edge\] table"),
            ("[collect.outline]", "[collect.line]", r"no \[collect\.outline\] table"),
            ('fill = "#ff8c1a40"', 'fill = "orange"', r"\[collect\] fill"),
            (
                "[levels.parent_outline]",
                "[levels.outline]",
                r"no \[levels\.parent_outline\] table",
            ),
            ("[underlay]", "[under]", r"no \[underlay\] table"),
            ("[1.0, 0.5, 0]", "[]", "tile_opacity_steps must be a list"),
            ("[1.0, 0.5, 0]", "[1.0, 1.5]", "tile_opacity_steps must be a list"),
            ("[1.0, 0.5, 0]", "[1.0, true]", "tile_opacity_steps must be a list"),
            ("[1.0, 0.5, 0]", '"1.0"', "tile_opacity_steps must be a list"),
            ("zoom_step = 1.2", "zoom_step = 1.0", "zoom_step must be greater than 1"),
            (
                "max_distance = 2.0",
                "max_distance = 0.5",
                "max_distance must be at least 1",
            ),
            (
                "max_tilt_deg = 60.0",
                "max_tilt_deg = 90.0",
                "max_tilt_deg must be below 90",
            ),
            ("pan_speed = 0.8", "pan_speed = 0", "pan_speed must be positive"),
        ],
    )
    def test_errors(self, tmp_path: Path, old: str, new: str, message: str) -> None:
        """Each check names the file and the field."""
        assert old in DISPLAY
        with pytest.raises(ValueError, match=message) as info:
            load(tmp_path, DISPLAY.replace(old, new, 1))
        assert "display.toml" in str(info.value)

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("layers = 3\n", r"\[layers\] must be a table"),
            ("[layers]\nlandform = 3\n", r"\[layers\.landform\] must be a table"),
        ],
    )
    def test_layers_shape(self, tmp_path: Path, text: str, message: str) -> None:
        """[layers] and each style must be tables."""
        base = DISPLAY[: DISPLAY.index("[layers.landform]")]
        if text.startswith("layers"):
            body = text + base
        else:
            body = base + text
        with pytest.raises(ValueError, match=message):
            load(tmp_path, body)
