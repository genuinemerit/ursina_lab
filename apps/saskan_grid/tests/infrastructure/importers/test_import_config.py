"""Tests for loading the land/water import settings (DD-012 D9)."""

from pathlib import Path

import pytest

from saskan_grid.infrastructure.config.import_config import load_land_water_settings

VALID = """
[water_colour]
hue_min_deg = 160
hue_max_deg = 240.5
saturation_min = 20
saturation_max = 255
value_min = 30
value_max = 140

[mask]
fill_px = 7
min_width_px = 9

[surface]
fraction_step = 0.05
land_below = 0.1
water_from = 0.9

[preview]
width_px = 1024
colours = 64
"""


def write(tmp_path: Path, text: str) -> Path:
    """Write a settings file and return its path."""
    path = tmp_path / "import_land_water.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_packaged() -> None:
    """The packaged settings load, with odd filter sizes."""
    settings = load_land_water_settings()
    assert settings.mask.fill_px % 2 == 1
    assert settings.mask.min_width_px % 2 == 1
    assert settings.surface.land_below < settings.surface.water_from


def test_valid(tmp_path: Path) -> None:
    """Every field is read, whole numbers as int."""
    settings = load_land_water_settings(write(tmp_path, VALID))
    assert settings.mask.colour.hue_max_deg == 240.5
    assert settings.mask.colour.value_max == 140
    assert isinstance(settings.mask.fill_px, int)
    assert settings.mask.min_width_px == 9
    assert settings.surface.fraction_step == 0.05
    assert settings.preview_width_px == 1024
    assert settings.preview_colours == 64


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("[preview]\nwidth_px = 1024", "", r"no \[preview\] table"),
        ("fill_px = 7", "fill_px = 8", "fill_px must be odd"),
        ("fill_px = 7", "fill_px = 7.0", "fill_px must be a whole number"),
        ("fill_px = 7", "fill_px = 101", "fill_px must be from 1 to 99"),
        ("fill_px = 7", "", "missing fill_px"),
        ("colours = 64", "colours = 300", "colours must be from 2 to 256"),
        ("value_min = 30", "value_min = 150", "value minimum exceeds maximum"),
        ("hue_min_deg = 160", "hue_min_deg = 250", "hue minimum exceeds"),
        ("land_below = 0.1", "land_below = 0.95", "land_below must not exceed"),
        ("fraction_step = 0.05", "fraction_step = 0", "fraction_step must be"),
    ],
)
def test_invalid(tmp_path: Path, old: str, new: str, message: str) -> None:
    """Bad settings are refused, naming the file and field."""
    path = write(tmp_path, VALID.replace(old, new))
    with pytest.raises(ValueError, match=message) as info:
        load_land_water_settings(path)
    assert str(path) in str(info.value)
