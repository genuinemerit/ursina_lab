"""
The land/water import report and preview image (DD-012 D8).

The report is Markdown, written beside the data for review; the preview shows
the cleaned water mask over a faded copy of the map.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from PIL import Image

from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.infrastructure.importers.files import boxes_text
from saskan_grid.infrastructure.importers.settings import LandWaterSettings

WATER_TINT = (40, 110, 220)
WATER_ALPHA = 0.6
MAP_FADE = 0.5


@dataclass(frozen=True, slots=True)
class ImportSummary:
    """
    What one land/water import found and did.

    Attributes:
        dataset: The dataset folder name.
        source: The image source id; imported records carry it.
        image: The image's alignment: its file, relative to the map data
            root, and its ignore boxes, left out of every count.
        tiles: How many tiles the dataset extent holds.
        surfaces: The imported surface value of each tile with a counted part
            on the image; the others (off it, or wholly ignored) got none.
        conflicts: Tiles left alone because another source holds them, by
            layer name.
        dry_run: True if no layer file was changed.
        changed: Tiles whose surface differs from the source's last import.
    """

    dataset: str
    source: str
    image: ImageAlignment
    tiles: int
    surfaces: Mapping[HexCoord, str]
    conflicts: Mapping[str, Sequence[HexCoord]]
    dry_run: bool
    changed: int = 0

    @property
    def off_image(self) -> int:
        """Tiles with no counted part on the image, which got no record."""
        return self.tiles - len(self.surfaces)


def report_markdown(summary: ImportSummary, settings: LandWaterSettings) -> str:
    """Return the import report as Markdown."""
    colour = settings.mask.colour
    surface = settings.surface
    counts = Counter(summary.surfaces.values())
    lines = [
        f"# Land/water import: {summary.dataset}",
        "",
        "Written by `saskan-import-land-water` (DD-012)"
        + (" as a dry run: no layer file was changed." if summary.dry_run else "."),
        "",
        f"- Image: `{summary.image.file}` (source `{summary.source}`)",
        f"- Ignored boxes (pixels): {boxes_text(summary.image.ignore_px)}",
        f"- Water colour: hue {colour.hue_min_deg:g}–{colour.hue_max_deg:g}°, "
        f"saturation {colour.saturation_min}–{colour.saturation_max}, "
        f"value {colour.value_min}–{colour.value_max}",
        f"- Mask: gaps up to {settings.mask.fill_px} px filled, "
        f"water under {settings.mask.min_width_px} px wide dropped",
        f"- Surface: land below {surface.land_below:g}, water from "
        f"{surface.water_from:g}; water_fraction in steps of "
        f"{surface.fraction_step:g}",
        "",
        "## Tiles",
        "",
        "| Surface | Tiles |",
        "| --- | ---: |",
    ]
    lines += [
        f"| {name} | {counts.get(name, 0)} |" for name in ("land", "water", "mixed")
    ]
    lines += [
        f"| off the image or ignored | {summary.off_image} |",
        f"| **total** | **{summary.tiles}** |",
        "",
        f"Surface changed since the last import from this source: "
        f"{summary.changed} tile(s).",
        "",
        "## Conflicts",
        "",
    ]
    found = {name: tiles for name, tiles in summary.conflicts.items() if tiles}
    if not found:
        lines.append("None: no tile holds a record from another source.")
    for name, tiles in sorted(found.items()):
        listed = ", ".join(f"[{tile.q}, {tile.r}]" for tile in tiles)
        lines.append(
            f"- `{name}`: {len(tiles)} tile(s) kept from another source: {listed}"
        )
    return "\n".join(lines) + "\n"


def preview_image(
    map_image: Image.Image, mask: Image.Image, width_px: int, colours: int
) -> Image.Image:
    """
    Return the water mask tinted over a faded copy of the map, scaled to
    width_px wide (never enlarged), with a palette of that many colours.
    """
    base = Image.blend(
        map_image.convert("RGB"), Image.new("RGB", map_image.size, "white"), MAP_FADE
    )
    tint = Image.new("RGB", map_image.size, WATER_TINT)
    alpha = mask.point(lambda level: round(level * WATER_ALPHA))
    preview = Image.composite(tint, base, alpha)
    if preview.width > width_px:
        height = max(1, round(preview.height * width_px / preview.width))
        preview = preview.resize((width_px, height), Image.Resampling.LANCZOS)
    return preview.quantize(colours)
