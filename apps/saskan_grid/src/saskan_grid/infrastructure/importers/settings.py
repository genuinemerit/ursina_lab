"""
Settings for the land/water importer (DD-012 D9), read from
``import_land_water.toml`` by ``infrastructure/config/import_config.py``.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ColourBounds:
    """
    Which pixel colours count as water (DD-012 D1), in HSV.

    Attributes:
        hue_min_deg: Lowest hue, in degrees (0–360).
        hue_max_deg: Highest hue, in degrees.
        saturation_min: Lowest saturation (0–255).
        saturation_max: Highest saturation.
        value_min: Lowest value (brightness, 0–255).
        value_max: Highest value.
    """

    hue_min_deg: float
    hue_max_deg: float
    saturation_min: int
    saturation_max: int
    value_min: int
    value_max: int


@dataclass(frozen=True, slots=True)
class MaskSettings:
    """
    The water mask (DD-012 D1, D2).

    Attributes:
        colour: Colours that count as water.
        fill_px: Gaps up to this many pixels inside water are filled (odd).
        min_width_px: Water thinner than this many pixels is dropped (odd).
    """

    colour: ColourBounds
    fill_px: int
    min_width_px: int


@dataclass(frozen=True, slots=True)
class SurfaceSettings:
    """
    From pixel shares to tile values (DD-012 D4, D5).

    Attributes:
        fraction_step: water_fraction is rounded to a multiple of this.
        land_below: A fraction below this is land.
        water_from: A fraction at or above this is water; between is mixed.
    """

    fraction_step: float
    land_below: float
    water_from: float


@dataclass(frozen=True, slots=True)
class LandWaterSettings:
    """
    All land/water import settings.

    Attributes:
        mask: The water mask.
        surface: Tile values.
        preview_width_px: The preview's width; it is never enlarged.
        preview_colours: Colours in the preview's palette, to keep it small.
    """

    mask: MaskSettings
    surface: SurfaceSettings
    preview_width_px: int
    preview_colours: int
