"""
Land and water from a painted map (DD-012, ADR-007 "Inkarnate map").

A pixel is water when its colour is the map's water colour (D1); the mask is
cleaned with Pillow's rank filters (D2); each tile's ``water_fraction`` is the
share of water pixels inside its hex (D3), rounded (D4), and its ``surface``
follows from that (D5). Re-imports keep records from other sources (D7).
"""

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.layer import Layer, LayerRecord
from saskan_grid.domain.models.registry import LayerValue
from saskan_grid.domain.services.alignment import world_to_pixel
from saskan_grid.domain.services.layout import corner_to_world
from saskan_grid.domain.services.places import tile_corners
from saskan_grid.infrastructure.importers.settings import (
    MaskSettings,
    SurfaceSettings,
)

WATER = 255
LAND = 0
_HUE_SCALE = 255 / 360  # Pillow keeps hue in 0-255


def water_mask(image: Image.Image, settings: MaskSettings) -> Image.Image:
    """
    Return a mask of the image: 255 where water, 0 where land (D1, D2).

    Gaps up to ``fill_px`` inside water are filled first (text over the sea),
    then water thinner than ``min_width_px`` is dropped (rivers, lines).
    """
    colour = settings.colour
    hue, saturation, value = image.convert("RGB").convert("HSV").split()
    mask = ImageChops.multiply(
        ImageChops.multiply(
            _between(
                hue,
                colour.hue_min_deg * _HUE_SCALE,
                colour.hue_max_deg * _HUE_SCALE,
            ),
            _between(saturation, colour.saturation_min, colour.saturation_max),
        ),
        _between(value, colour.value_min, colour.value_max),
    )
    mask = _close(mask, settings.fill_px)
    return _open(mask, settings.min_width_px)


def _between(band: Image.Image, low: float, high: float) -> Image.Image:
    return band.point(lambda level: WATER if low <= level <= high else LAND)


def _close(mask: Image.Image, size: int) -> Image.Image:
    """Grow then shrink water: fills gaps narrower than size."""
    if size <= 1:
        return mask
    return mask.filter(ImageFilter.MaxFilter(size)).filter(ImageFilter.MinFilter(size))


def _open(mask: Image.Image, size: int) -> Image.Image:
    """Shrink then grow water: drops water narrower than size."""
    if size <= 1:
        return mask
    return mask.filter(ImageFilter.MinFilter(size)).filter(ImageFilter.MaxFilter(size))


def tile_fractions(
    mask: Image.Image,
    alignment: ImageAlignment,
    spec: GridSpec,
    tiles: Iterable[HexCoord],
) -> dict[HexCoord, float]:
    """
    Return each tile's share of water pixels, over the part of its hex on the
    image (D3). Tiles with no part on the image are left out.
    """
    fractions: dict[HexCoord, float] = {}
    for tile in tiles:
        corners = [
            world_to_pixel(alignment, corner_to_world(spec, corner))
            for corner in tile_corners(tile)
        ]
        share = _water_share(mask, corners)
        if share is not None:
            fractions[tile] = share
    return fractions


def _water_share(mask: Image.Image, corners: list[tuple[float, float]]) -> float | None:
    """Return the water share inside a polygon's on-image part, if any."""
    width, height = mask.size
    left = max(0, math.floor(min(x for x, _ in corners)))
    top = max(0, math.floor(min(y for _, y in corners)))
    right = min(width, math.ceil(max(x for x, _ in corners)))
    bottom = min(height, math.ceil(max(y for _, y in corners)))
    if right <= left or bottom <= top:
        return None
    shape = Image.new("L", (right - left, bottom - top), 0)
    ImageDraw.Draw(shape).polygon([(x - left, y - top) for x, y in corners], fill=255)
    inside = ImageStat.Stat(shape).sum[0] / 255
    if inside == 0:
        return None
    water = ImageStat.Stat(mask.crop((left, top, right, bottom)), shape).sum[0]
    return float(water / 255 / inside)


def rounded(fraction: float, step: float) -> float:
    """
    Return the fraction rounded to a multiple of step, within [0, 1] (D4).

    Example:
        >>> rounded(0.337, 0.05)
        0.35
    """
    return min(1.0, max(0.0, round(round(fraction / step) * step, 6)))


def surface_for(fraction: float, settings: SurfaceSettings) -> str:
    """Return ``land``, ``water`` or ``mixed`` for a water fraction (D5)."""
    if fraction < settings.land_below:
        return "land"
    if fraction >= settings.water_from:
        return "water"
    return "mixed"


@dataclass(frozen=True, slots=True)
class Merged:
    """
    A layer's records after an import (D7).

    Attributes:
        records: Records from other sources, unchanged, then the imported
            records, one per value.
        conflicts: Tiles the import had a value for but left alone, because
            a record from another source holds them.
    """

    records: tuple[LayerRecord, ...]
    conflicts: tuple[HexCoord, ...]


def merge(
    existing: Layer | None, imported: Mapping[HexCoord, LayerValue], source: str
) -> Merged:
    """
    Replace the source's own records with the imported values (D7).

    Records from other sources are kept, and their tiles are not imported.
    Imported tiles are grouped into one record per value, sorted by value,
    with tiles sorted by (q, r), so the same import gives the same records.
    """
    kept = tuple(
        record
        for record in (existing.records if existing is not None else ())
        if record.source != source
    )
    taken = {tile for record in kept for tile in record.tiles}
    groups: dict[LayerValue, list[HexCoord]] = {}
    for tile, value in imported.items():
        if tile not in taken:
            groups.setdefault(value, []).append(tile)
    new = tuple(
        LayerRecord(tuple(sorted(tiles, key=tile_key)), value, source)
        for value, tiles in sorted(groups.items(), key=lambda item: _value_key(item[0]))
    )
    conflicts = tuple(
        sorted((tile for tile in imported if tile in taken), key=tile_key)
    )
    return Merged(kept + new, conflicts)


def tile_key(tile: HexCoord) -> tuple[int, int]:
    """Sort key for tiles: by q, then r."""
    return tile.q, tile.r


def _value_key(value: LayerValue) -> tuple[int, float, str]:
    if isinstance(value, (int, float)):
        return 0, float(value), ""
    return 1, 0.0, str(value)
