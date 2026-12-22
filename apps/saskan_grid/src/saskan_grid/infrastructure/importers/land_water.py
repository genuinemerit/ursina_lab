"""
Land and water from a painted map (DD-012, ADR-007 "Inkarnate map").

A pixel is water when its colour is the map's water colour (D1); the mask is
cleaned with Pillow's rank filters (D2); each tile's ``water_fraction`` is the
share of water pixels inside its hex (D3), leaving out the image's ignore
boxes (DD-018 D3), rounded (D4), and its ``surface`` follows from that (D5).
Re-imports keep records from other sources (D7), unless a judge says the
import refines them (DD-019 D2).
"""

import dataclasses
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from enum import Enum

from PIL import Image, ImageChops, ImageFilter

from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.layer import Layer, LayerRecord
from saskan_grid.domain.models.registry import LayerValue
from saskan_grid.domain.models.time import ALWAYS
from saskan_grid.infrastructure.importers.pixels import (
    counted,
    hex_corners,
    hex_window,
    kept_pixels,
    value_counts,
)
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
    image and outside the ignore boxes (D3). Tiles with no such part are left
    out.
    """
    keep = kept_pixels(alignment, mask.size)
    fractions: dict[HexCoord, float] = {}
    for tile in tiles:
        share = water_share(mask, hex_corners(alignment, spec, tile), keep)
        if share is not None:
            fractions[tile] = share
    return fractions


def water_share(
    mask: Image.Image,
    corners: list[tuple[float, float]],
    keep: Image.Image | None = None,
) -> float | None:
    """Return the water share over a polygon's counted pixels, if any."""
    window = hex_window(mask.size, corners, keep)
    if window is None:
        return None
    return value_counts(mask, window)[WATER] / counted(window)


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


class Outcome(Enum):
    """
    How a held value relates to an imported one (DD-019 D2).

    SAME: they are equal. NARROWER: the held value is more specific, so it
    stays. BROADER: the imported value refines it, so the tile moves to the
    import. CONFLICT: anything else.
    """

    SAME = "same"
    NARROWER = "narrower"
    BROADER = "broader"
    CONFLICT = "conflict"


Judge = Callable[[LayerValue, LayerValue], Outcome]
"""Given a held value and the imported value for a tile, says how they relate."""


@dataclass(frozen=True, slots=True)
class Merged:
    """
    A layer's records after an import (DD-012 D7, DD-019 D2).

    Attributes:
        records: Records from other sources, less any tiles that moved to
            the import (records left with no tile are dropped), then the
            imported records, one per value.
        held: For each tile the import found that another source holds, the
            holding record and the imported value.
        conflicts: Held tiles left alone because the values do not fit.
        refined: Held tiles that moved to the import, which refines them.
        agreed: Held tiles whose record already has the imported value.
        narrower: Held tiles whose record is already more specific.
        uncovered: Tiles this source held before and that now have no record.
    """

    records: tuple[LayerRecord, ...]
    held: Mapping[HexCoord, tuple[LayerRecord, LayerValue]]
    conflicts: tuple[HexCoord, ...]
    refined: tuple[HexCoord, ...] = ()
    agreed: tuple[HexCoord, ...] = ()
    narrower: tuple[HexCoord, ...] = ()
    uncovered: tuple[HexCoord, ...] = ()


def merge(
    existing: Layer | None,
    imported: Mapping[HexCoord, LayerValue],
    source: str,
    judge: Judge | None = None,
) -> Merged:
    """
    Replace the source's own records with the imported values (DD-012 D7).

    Records from other sources are kept. A tile they hold is not imported,
    unless the judge says the imported value refines the held one and that
    is the tile's only record, with no time limits: the tile then moves to
    the import (DD-019 D2). Without a judge every held tile is a conflict.
    Imported tiles are grouped into one record per value, sorted by value,
    with tiles sorted by (q, r), so the same import gives the same records.
    """
    records = existing.records if existing is not None else ()
    kept = tuple(record for record in records if record.source != source)
    holders = _holders(kept)
    outcomes = {
        tile: _outcome(holders[tile], value, judge)
        for tile, value in imported.items()
        if tile in holders
    }
    moved = {tile for tile, outcome in outcomes.items() if outcome is Outcome.BROADER}
    new = _grouped(
        {
            tile: value
            for tile, value in imported.items()
            if tile not in holders or tile in moved
        },
        source,
    )
    remaining = _without(kept, moved)
    covered = {tile for record in remaining + new for tile in record.tiles}
    before = {
        tile for record in records if record.source == source for tile in record.tiles
    }

    def having(outcome: Outcome) -> tuple[HexCoord, ...]:
        return _sorted(tile for tile, found in outcomes.items() if found is outcome)

    return Merged(
        records=remaining + new,
        held={tile: (holders[tile][0], imported[tile]) for tile in outcomes},
        conflicts=having(Outcome.CONFLICT),
        refined=having(Outcome.BROADER),
        agreed=having(Outcome.SAME),
        narrower=having(Outcome.NARROWER),
        uncovered=_sorted(before - covered),
    )


def _holders(records: tuple[LayerRecord, ...]) -> dict[HexCoord, list[LayerRecord]]:
    """Return each tile's records, in order."""
    holders: dict[HexCoord, list[LayerRecord]] = {}
    for record in records:
        for tile in record.tiles:
            holders.setdefault(tile, []).append(record)
    return holders


def _grouped(
    values: Mapping[HexCoord, LayerValue], source: str
) -> tuple[LayerRecord, ...]:
    """Return one record per value, sorted by value, tiles sorted by (q, r)."""
    groups: dict[LayerValue, list[HexCoord]] = {}
    for tile, value in values.items():
        groups.setdefault(value, []).append(tile)
    return tuple(
        LayerRecord(_sorted(tiles), value, source)
        for value, tiles in sorted(groups.items(), key=lambda item: _value_key(item[0]))
    )


def _outcome(
    holding: list[LayerRecord], value: LayerValue, judge: Judge | None
) -> Outcome:
    """Judge a held tile; several records or time limits make a conflict."""
    if judge is None or len(holding) > 1 or holding[0].validity != ALWAYS:
        return Outcome.CONFLICT
    return judge(holding[0].value, value)


def _without(
    records: tuple[LayerRecord, ...], moved: set[HexCoord]
) -> tuple[LayerRecord, ...]:
    """Return the records less the moved tiles, dropping emptied records."""
    if not moved:
        return records
    result = []
    for record in records:
        tiles = tuple(tile for tile in record.tiles if tile not in moved)
        if tiles:
            result.append(dataclasses.replace(record, tiles=tiles))
    return tuple(result)


def _sorted(tiles: Iterable[HexCoord]) -> tuple[HexCoord, ...]:
    return tuple(sorted(tiles, key=tile_key))


def tile_key(tile: HexCoord) -> tuple[int, int]:
    """Sort key for tiles: by q, then r."""
    return tile.q, tile.r


def _value_key(value: LayerValue) -> tuple[int, float, str]:
    if isinstance(value, (int, float)):
        return 0, float(value), ""
    return 1, 0.0, str(value)
