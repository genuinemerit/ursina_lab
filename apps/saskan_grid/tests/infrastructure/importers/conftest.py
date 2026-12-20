"""Shared fixtures for importer tests: small synthetic maps."""

from pathlib import Path

import pytest
from PIL import Image

from saskan_grid.data.repositories import load_registry
from saskan_grid.domain.models import Registry
from saskan_grid.infrastructure.importers.settings import (
    ColourBounds,
    LandWaterSettings,
    MaskSettings,
    SurfaceSettings,
)

WATER_RGB = (77, 100, 106)
LAND_RGB = (160, 130, 90)
TEXT_RGB = (250, 250, 250)

COLOUR = ColourBounds(160, 240, 20, 255, 30, 140)
MASK = MaskSettings(COLOUR, fill_px=3, min_width_px=5)
SURFACE = SurfaceSettings(fraction_step=0.05, land_below=0.1, water_from=0.9)
SETTINGS = LandWaterSettings(MASK, SURFACE, preview_width_px=100, preview_colours=64)

REGISTRY = """
[layers.water_fraction]
category = "geographic"
kind = "num"
unit = "fraction"
range = [0, 1]
aggregate = "mean"

[layers.surface]
category = "geographic"
kind = "enum"
values = ["land", "water", "mixed"]
aggregate = "mode"
"""

DATASET = """
level = "L0"
underlay = "source.map"

[extent]
min_x_km = -90.0
min_y_km = -40.0
max_x_km = 90.0
max_y_km = 40.0
"""

SOURCES = """
[[sources]]
id = "source.map"
name = "source.map.name"
date = "2026-12-20"

[sources.image]
file = "map.png"
width_px = 200
height_px = 100
km_per_px = 1.0
origin_px = [100, 50]

[[sources]]
id = "source.hand"
name = "source.hand.name"
date = "2026-12-20"
"""


def half_map(width: int = 200, height: int = 100) -> Image.Image:
    """Return a map whose west half is water and east half land."""
    image = Image.new("RGB", (width, height), LAND_RGB)
    image.paste(WATER_RGB, (0, 0, width // 2, height))
    return image


@pytest.fixture(name="map_root")
def fixture_map_root(tmp_path: Path) -> Path:
    """A map data root holding registry.toml, map.png and a dataset 'test'."""
    (tmp_path / "registry.toml").write_text(REGISTRY, encoding="utf-8")
    half_map().save(tmp_path / "map.png")
    folder = tmp_path / "test"
    (folder / "layers").mkdir(parents=True)
    (folder / "dataset.toml").write_text(DATASET, encoding="utf-8")
    (folder / "sources.toml").write_text(SOURCES, encoding="utf-8")
    return tmp_path


@pytest.fixture(name="registry")
def fixture_registry(map_root: Path) -> Registry:
    """The registry with water_fraction and surface."""
    return load_registry(map_root / "registry.toml")
