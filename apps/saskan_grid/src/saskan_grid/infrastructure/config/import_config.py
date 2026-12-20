"""
Load the land/water import settings (``import_land_water.toml``, DD-012 D9).

The packaged file (next to this module) is used unless another is given.
"""

from pathlib import Path
from typing import Any

from saskan_grid.infrastructure.config.toml_config import number, read_config
from saskan_grid.infrastructure.importers.settings import (
    ColourBounds,
    LandWaterSettings,
    MaskSettings,
    SurfaceSettings,
)

DEFAULT_CONFIG_NAME = "import_land_water.toml"


def load_land_water_settings(path: Path | None = None) -> LandWaterSettings:
    """
    Load the land/water import settings.

    Raises:
        ValueError: If the file cannot be read or a setting is missing or
            invalid. The message names the file and the field.
    """
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    reader = _Reader(source, data)
    return LandWaterSettings(
        mask=MaskSettings(
            colour=reader.colour(),
            fill_px=reader.odd("mask", "fill_px"),
            min_width_px=reader.odd("mask", "min_width_px"),
        ),
        surface=reader.surface(),
        preview_width_px=reader.whole("preview", "width_px", 1, 100_000),
        preview_colours=reader.whole("preview", "colours", 2, 256),
    )


class _Reader:
    """Reads and checks fields, naming the file and table in errors."""

    def __init__(self, source: str, data: dict[str, Any]) -> None:
        self.source = source
        self.data = data

    def table(self, name: str) -> dict[str, Any]:
        """Return a table, or raise naming it."""
        table = self.data.get(name)
        if not isinstance(table, dict):
            raise ValueError(f"{self.source}: no [{name}] table")
        return table

    def ranged(self, table: str, name: str, low: float, high: float) -> float:
        """Return a number within [low, high]."""
        value = number(self.table(table), name, table, self.source)
        if not low <= value <= high:
            raise ValueError(
                f"{self.source}: [{table}] {name} must be from {low:g} to {high:g}"
            )
        return value

    def whole(self, table: str, name: str, low: int, high: int) -> int:
        """Return a whole number within [low, high]."""
        raw = self.table(table).get(name)
        if isinstance(raw, float):
            raise ValueError(f"{self.source}: [{table}] {name} must be a whole number")
        return int(self.ranged(table, name, low, high))

    def odd(self, table: str, name: str) -> int:
        """Return an odd whole number of pixels, at least 1."""
        value = self.whole(table, name, 1, 99)
        if value % 2 == 0:
            raise ValueError(f"{self.source}: [{table}] {name} must be odd")
        return value

    def colour(self) -> ColourBounds:
        """Return the water colour bounds, each pair in order."""
        bounds = ColourBounds(
            hue_min_deg=self.ranged("water_colour", "hue_min_deg", 0, 360),
            hue_max_deg=self.ranged("water_colour", "hue_max_deg", 0, 360),
            saturation_min=self.whole("water_colour", "saturation_min", 0, 255),
            saturation_max=self.whole("water_colour", "saturation_max", 0, 255),
            value_min=self.whole("water_colour", "value_min", 0, 255),
            value_max=self.whole("water_colour", "value_max", 0, 255),
        )
        for low, high, name in (
            (bounds.hue_min_deg, bounds.hue_max_deg, "hue"),
            (bounds.saturation_min, bounds.saturation_max, "saturation"),
            (bounds.value_min, bounds.value_max, "value"),
        ):
            if low > high:
                raise ValueError(
                    f"{self.source}: [water_colour] {name} minimum exceeds maximum"
                )
        return bounds

    def surface(self) -> SurfaceSettings:
        """Return the surface thresholds, land below water."""
        settings = SurfaceSettings(
            fraction_step=self.ranged("surface", "fraction_step", 0.001, 1),
            land_below=self.ranged("surface", "land_below", 0, 1),
            water_from=self.ranged("surface", "water_from", 0, 1),
        )
        if settings.land_below > settings.water_from:
            raise ValueError(
                f"{self.source}: [surface] land_below must not exceed water_from"
            )
        return settings
