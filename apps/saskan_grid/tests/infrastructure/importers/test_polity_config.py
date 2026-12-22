"""Tests for loading the polity border import settings (DD-018 D7, DD-019 D1)."""

from pathlib import Path

import pytest

from saskan_grid.infrastructure.config.import_config import (
    CONFIG_DIR,
    load_polity_settings,
    polity_settings_path,
)
from saskan_grid.infrastructure.importers.settings import Seed

VALID = """
source = "source.lands"
scale = 0.5

[lines]
darker_by = 30
value_max = 120.0
close_px = 5
edge_px = 12

[tiles]
min_land_share = 0.05
review_below = 0.7

[preview]
width_px = 1024
colours = 64

[[seeds]]
polity = "land.west"
at_px = [[10, 20], [30, 40]]

[[seeds]]
polity = "zone.isles"
box_px = [[0, 0, 50, 60]]
"""


def write(tmp_path: Path, text: str) -> Path:
    """Write a settings file and return its path."""
    path = tmp_path / "import_polities.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_packaged() -> None:
    """The packaged settings load and name the lands map source."""
    settings = load_polity_settings()
    assert settings.source == "source.saskan_lands"
    assert settings.lines.close_px % 2 == 1
    assert any(seed.polity == "land.saskantinon" for seed in settings.seeds)


def test_regions() -> None:
    """The packaged regions settings load and seed every region (DD-019)."""
    settings = load_polity_settings(polity_settings_path("import_polities_regions"))
    assert settings.source == "source.saskan_regions"
    regions = [seed for seed in settings.seeds if seed.polity.startswith("region.")]
    assert len(regions) == 10


def test_settings_path() -> None:
    """None is the packaged default; .toml is optional; a path is kept."""
    assert polity_settings_path(None) is None
    assert polity_settings_path("x.toml") == CONFIG_DIR / "x.toml"
    assert polity_settings_path("x") == CONFIG_DIR / "x.toml"
    assert polity_settings_path("maps/x.toml") == Path("maps/x.toml")


def test_valid(tmp_path: Path) -> None:
    """Every field is read, whole numbers as int, seeds as tuples."""
    settings = load_polity_settings(write(tmp_path, VALID))
    assert settings.scale == 0.5
    assert settings.lines.value_max == 120 and isinstance(settings.lines.value_max, int)
    assert settings.lines.edge_px == 12
    assert settings.min_land_share == 0.05
    assert settings.review_below == 0.7
    assert settings.preview_width_px == 1024
    assert settings.preview_colours == 64
    assert settings.seeds == (
        Seed("land.west", ((10, 20), (30, 40))),
        Seed("zone.isles", (), ((0, 0, 50, 60),)),
    )


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("close_px = 5", "close_px = 4", "close_px must be odd"),
        (
            "[0, 0, 50, 60]",
            "[50, 0, 50, 60]",
            r"seed 2 \(zone.isles\) box \[50, 0, 50, 60\]",
        ),
        ("at_px = [[10, 20], [30, 40]]", "", r"\$\.seeds\[0\]"),
        ("scale = 0.5", "scale = 2", r"\$\.scale: 2 is greater than"),
        ("[10, 20]", "[10]", r"\$\.seeds\[0\]\.at_px\[0\]"),
        ('source = "source.lands"', 'source = "Lands"', r"\$\.source: 'Lands'"),
        ("edge_px = 12", "edge_px = 12\nedge = 1", r"\$\.lines: .*'edge'"),
    ],
)
def test_invalid(tmp_path: Path, old: str, new: str, message: str) -> None:
    """Bad settings are refused, naming the file and field."""
    path = write(tmp_path, VALID.replace(old, new))
    with pytest.raises(ValueError, match=message) as info:
        load_polity_settings(path)
    assert str(path) in str(info.value)
