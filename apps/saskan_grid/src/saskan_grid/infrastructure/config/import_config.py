"""
Load the land/water import settings (``import_land_water.toml``, DD-012 D9).

The packaged file (next to this module) is used unless another is given.
"""

from pathlib import Path
from typing import Any

from saskan_grid.infrastructure.config.toml_config import read_config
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

    Ranges and types are checked by ``import_land_water.schema.json``; here
    only odd sizes and the order of each min / max pair. Whole numbers may be
    written ``7`` or ``7.0``.

    Raises:
        ValueError: If the file cannot be read or a setting is missing or
            invalid. The message names the file and the field.
    """
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    mask, surface, preview = data["mask"], data["surface"], data["preview"]
    for name in ("fill_px", "min_width_px"):
        if mask[name] % 2 == 0:
            raise ValueError(f"{source}: [mask] {name} must be odd")
    return LandWaterSettings(
        mask=MaskSettings(
            colour=_colour(data["water_colour"], source),
            fill_px=int(mask["fill_px"]),
            min_width_px=int(mask["min_width_px"]),
        ),
        surface=_surface(surface, source),
        preview_width_px=int(preview["width_px"]),
        preview_colours=int(preview["colours"]),
    )


def _colour(table: dict[str, Any], source: str) -> ColourBounds:
    """Return the water colour bounds, each pair in order."""
    bounds = ColourBounds(
        hue_min_deg=float(table["hue_min_deg"]),
        hue_max_deg=float(table["hue_max_deg"]),
        saturation_min=int(table["saturation_min"]),
        saturation_max=int(table["saturation_max"]),
        value_min=int(table["value_min"]),
        value_max=int(table["value_max"]),
    )
    for low, high, name in (
        (bounds.hue_min_deg, bounds.hue_max_deg, "hue"),
        (bounds.saturation_min, bounds.saturation_max, "saturation"),
        (bounds.value_min, bounds.value_max, "value"),
    ):
        if low > high:
            raise ValueError(f"{source}: [water_colour] {name} minimum exceeds maximum")
    return bounds


def _surface(table: dict[str, Any], source: str) -> SurfaceSettings:
    """Return the surface thresholds, land below water."""
    settings = SurfaceSettings(
        fraction_step=float(table["fraction_step"]),
        land_below=float(table["land_below"]),
        water_from=float(table["water_from"]),
    )
    if settings.land_below > settings.water_from:
        raise ValueError(f"{source}: [surface] land_below must not exceed water_from")
    return settings
