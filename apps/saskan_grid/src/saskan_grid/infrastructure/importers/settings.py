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


# --- Polity border import (DD-018 D7), from import_polities.toml ---


@dataclass(frozen=True, slots=True)
class Seed:
    """
    Where a polity's area starts (DD-018 D7 step 3), in source image pixels.

    Attributes:
        polity: The polity catalog id.
        at_px: Points; a flood fill over land starts from each.
        box_px: Boxes; every land pixel in them that no fill reached joins
            the polity, e.g. an island group.
    """

    polity: str
    at_px: tuple[tuple[int, int], ...] = ()
    box_px: tuple[tuple[int, int, int, int], ...] = ()


@dataclass(frozen=True, slots=True)
class LineSettings:
    """
    How border lines are found (DD-018 D7 step 1).

    Attributes:
        darker_by: A line pixel is at least this much darker (0–255) on the
            lands map than on the underlay...
        value_max: ...and no brighter than this on the lands map.
        close_px: Lines are thickened by this many pixels (odd) to seal gaps.
        edge_px: A frame this many pixels deep round the image is a barrier
            too, so lines that stop just short of the edge still seal.
    """

    darker_by: int
    value_max: int
    close_px: int
    edge_px: int


@dataclass(frozen=True, slots=True)
class PolitySettings:
    """
    All polity border import settings.

    Attributes:
        source: The source id of the lands map image.
        scale: Working scale; 0.5 works on an image half the size each way.
        lines: Border line detection.
        min_land_share: A tile needs at least this share of its pixels in a
            polity's area to get a record (open sea gets none).
        review_below: Tiles whose winning polity holds less than this share
            of their labelled pixels are listed for review.
        seeds: Where each polity's area starts, in order.
        preview_width_px: The preview's width; it is never enlarged.
        preview_colours: Colours in the preview's palette.
    """

    source: str
    scale: float
    lines: LineSettings
    min_land_share: float
    review_below: float
    seeds: tuple[Seed, ...]
    preview_width_px: int
    preview_colours: int
