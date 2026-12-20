"""Tests for display.toml and its loader."""

from pathlib import Path

import pytest

from saskan_grid.domain.models import (
    Aggregate,
    Category,
    LayerDef,
    Registry,
    Unit,
    ValueKind,
)
from saskan_grid.infrastructure.config import load_display_settings
from saskan_grid.infrastructure.map_data import load_configured_map
from saskan_grid.presentation.style import DisplaySettings

REGISTRY = Registry(
    {
        "landform": LayerDef(
            "landform",
            Category.GEOGRAPHIC,
            ValueKind.ENUM,
            Aggregate.MODE,
            values=("plains", "hills"),
        ),
        "elevation_m": LayerDef(
            "elevation_m",
            Category.GEOGRAPHIC,
            ValueKind.NUM,
            Aggregate.MEAN,
            unit=Unit.M,
        ),
        "polity": LayerDef(
            "polity",
            Category.POLITICAL,
            ValueKind.REF,
            Aggregate.MODE,
            catalog="polities",
        ),
        "claims": LayerDef(
            "claims",
            Category.POLITICAL,
            ValueKind.REFS,
            Aggregate.UNION,
            catalog="polities",
        ),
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

[keys]
next_layer = "tab"
previous_layer = "shift+tab"
day_forward = "]"
day_back = "["
toggle_borders = "b"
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
        assert settings.keys.previous_layer == "shift+tab"
        assert settings.palette.outline[3] == pytest.approx(128 / 255)
        assert settings.style("polity").colors["province.kahilaqor"] == (
            1.0,
            0.0,
            0.0,
            1.0,
        )
        assert settings.style("elevation_m").high == (1.0, 1.0, 1.0, 1.0)
        assert not settings.style("surface").colors
        assert settings.keys.quit == "control+w"
        assert settings.borders.province.dash == (5.0, 3.0)
        assert settings.borders.land.dash is None
        assert settings.claims.spacing_km == 6.0
        assert settings.claims.line.color[3] == pytest.approx(0xB0 / 255)

    def test_packaged(self) -> None:
        """The shipped display.toml fits the test bed."""
        world = load_configured_map()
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
            ('layer = "landform"', 'layer = "surface"', "not in the dataset"),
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
