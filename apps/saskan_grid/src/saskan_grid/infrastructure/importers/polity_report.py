"""
The polity border import report and preview image (DD-018 D8).

The report is Markdown, written beside the data for review. Tiles to check
are listed as ``tiles = [...]`` lines, ready to paste into a layer file. The
preview shows each polity's area in its own colour over a faded underlay,
with border lines dark and land no seed reached in red.
"""

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from PIL import Image

from saskan_grid.domain.models.catalog import PixelBox
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.infrastructure.importers.files import boxes_text
from saskan_grid.infrastructure.importers.land_water import tile_key
from saskan_grid.infrastructure.importers.polities import (
    Fill,
    TilePolity,
    TileResult,
)
from saskan_grid.infrastructure.importers.settings import PolitySettings, Seed

LINE_RGB = (30, 30, 30)
UNREACHED_RGB = (230, 30, 30)
AREA_ALPHA = 0.55
MAP_FADE = 0.5


@dataclass(frozen=True, slots=True)
class PolityImport:
    """
    What one polity border import found and did.

    Attributes:
        dataset: The dataset folder name.
        source: The lands map source id; imported records carry it.
        images: The lands map file and the underlay file it was compared
            with, relative to the map data root.
        ignore_px: The ignore boxes left out of every count.
        tiles: How many tiles the dataset extent holds.
        result: Each tile's polity and purity, tiles that took their
            neighbours' polity (usually under a big label), and land tiles no
            seed reached, which got no record. Conflicting tiles are left out.
        conflicts: Tiles left alone because another source holds them.
        dry_run: True if no layer file was changed.
    """

    dataset: str
    source: str
    images: tuple[str, str]
    ignore_px: tuple[PixelBox, ...]
    tiles: int
    result: TileResult
    conflicts: tuple[HexCoord, ...]
    dry_run: bool


def report_markdown(summary: PolityImport, settings: PolitySettings) -> str:
    """Return the import report as Markdown."""
    lines = [
        f"# Polity border import: {summary.dataset}",
        "",
        "Written by `saskan-import-polities` (DD-018)"
        + (" as a dry run: no layer file was changed." if summary.dry_run else "."),
        "",
        f"- Lands map: `{summary.images[0]}` (source `{summary.source}`)",
        f"- Compared with: `{summary.images[1]}`",
        f"- Ignored boxes (pixels): {boxes_text(summary.ignore_px)}",
        f"- Lines: at least {settings.lines.darker_by} darker, value at most "
        f"{settings.lines.value_max}, thickened {settings.lines.close_px} px; "
        f"edge frame {settings.lines.edge_px} px; working scale {settings.scale:g}",
        f"- Tiles: a record needs {settings.min_land_share:g} of the tile in a "
        f"polity's area; review below purity {settings.review_below:g}",
        "",
        "## Seeds",
        "",
    ]
    lines += [_seed_line(seed) for seed in settings.seeds]
    counts = Counter(result.polity for result in summary.result.assigned.values())
    lines += ["", "## Tiles", "", "| Polity | Tiles |", "| --- | ---: |"]
    lines += [f"| `{polity}` | {count} |" for polity, count in sorted(counts.items())]
    lines += [
        f"| no record (open sea, off the image) | "
        f"{summary.tiles - len(summary.result.assigned)} |",
        f"| **total** | **{summary.tiles}** |",
        "",
        f"## To review: purity below {settings.review_below:g}",
        "",
    ]
    review = _by_polity(
        summary.result.assigned,
        (
            tile
            for tile, result in summary.result.assigned.items()
            if result.purity < settings.review_below
        ),
    )
    if not review:
        lines.append("None.")
    for polity, tile_list in review.items():
        lines.append(f"- `{polity}`: {len(tile_list)} tile(s)")
        lines.append(f"  `tiles = {_tiles_text(tile_list)}`")
    lines += ["", "## Filled from their neighbours", ""]
    neighboured = sorted(summary.result.from_neighbours, key=tile_key)
    if neighboured:
        lines.append(
            f"{len(neighboured)} tile(s) no seed reached (usually under a label) "
            "took the polity all their neighbours share: "
            f"`tiles = {_tiles_text(neighboured)}`"
        )
    else:
        lines.append("None.")
    lines += ["", "## Land no seed reached", ""]
    if summary.result.unreached:
        lines.append(
            f"{len(summary.result.unreached)} tile(s), no record; give them a seed, or "
            "a polity by hand: "
            f"`tiles = {_tiles_text(sorted(summary.result.unreached, key=tile_key))}`"
        )
    else:
        lines.append("None.")
    lines += ["", "## Conflicts", ""]
    if summary.conflicts:
        lines.append(
            f"{len(summary.conflicts)} tile(s) kept from another source: "
            f"`tiles = {_tiles_text(summary.conflicts)}`"
        )
    else:
        lines.append("None: no tile holds a record from another source.")
    return "\n".join(lines) + "\n"


def _seed_line(seed: Seed) -> str:
    parts = [f"- `{seed.polity}`"]
    if seed.at_px:
        parts.append("at " + ", ".join(str(list(point)) for point in seed.at_px))
    if seed.box_px:
        parts.append("boxes " + boxes_text(seed.box_px))
    return " ".join(parts)


def _by_polity(
    assigned: dict[HexCoord, TilePolity], tiles: Iterable[HexCoord]
) -> dict[str, list[HexCoord]]:
    """Return the tiles grouped by their polity, polities and tiles sorted."""
    groups: dict[str, list[HexCoord]] = {}
    for tile in sorted(tiles, key=tile_key):
        groups.setdefault(assigned[tile].polity, []).append(tile)
    return dict(sorted(groups.items()))


def _tiles_text(tiles: Sequence[HexCoord]) -> str:
    """
    Return tiles as a TOML list.

    Example:
        >>> _tiles_text([HexCoord(1, -1, 0), HexCoord(0, 2, -2)])
        '[[1, -1], [0, 2]]'
    """
    return "[" + ", ".join(f"[{tile.q}, {tile.r}]" for tile in tiles) + "]"


# Distinct area colours, used in seed order, then repeated.
AREA_RGB = (
    (60, 170, 60),
    (150, 90, 200),
    (230, 150, 40),
    (60, 130, 220),
    (200, 70, 110),
    (40, 180, 180),
    (170, 120, 50),
    (240, 110, 200),
    (120, 160, 40),
    (250, 220, 60),
)


def area_colour(index: int) -> tuple[int, int, int]:
    """
    Return the colour of the seed at index (from 0).

    Example:
        >>> area_colour(0) == area_colour(len(AREA_RGB))
        True
    """
    return AREA_RGB[index % len(AREA_RGB)]


def preview_image(
    underlay: Image.Image,
    filled: Fill,
    lines: Image.Image,
    polities: Sequence[str],
    settings: PolitySettings,
) -> Image.Image:
    """
    Return the areas over a faded underlay, at the working size, scaled to
    the preview width (never enlarged), with a small palette.
    """
    size = filled.labels.size
    base = Image.blend(
        underlay.convert("RGB").resize(size),
        Image.new("RGB", size, "white"),
        MAP_FADE,
    )
    palette = [0, 0, 0]
    for index in range(len(polities)):
        palette += list(area_colour(index))
    labels = filled.labels.copy()
    labels.putpalette(palette + [0] * (768 - len(palette)))
    alpha = filled.labels.point(lambda level: round(255 * AREA_ALPHA) if level else 0)
    preview = Image.composite(labels.convert("RGB"), base, alpha)
    preview.paste(UNREACHED_RGB, mask=filled.unreached)
    line_part = lines.resize(size, Image.Resampling.BOX).point(
        lambda level: 255 if level > 0 else 0
    )
    preview.paste(LINE_RGB, mask=line_part)
    if preview.width > settings.preview_width_px:
        height = max(
            1, round(preview.height * settings.preview_width_px / preview.width)
        )
        preview = preview.resize(
            (settings.preview_width_px, height), Image.Resampling.LANCZOS
        )
    return preview.quantize(settings.preview_colours)
