"""
The land/water import command (DD-012 D10):
``poetry run saskan-import-land-water [--dataset NAME] [--dry-run]``.

Reads the dataset's underlay image, fills its ``water_fraction`` and
``surface`` layers and writes the report and preview to ``imports/`` in the
dataset folder. The new layer files are checked by reloading the dataset;
if that fails, the old files are put back.
"""

from collections.abc import Callable, Sequence
from pathlib import Path

from PIL import Image

from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.registry import LayerValue
from saskan_grid.domain.services.layout import hexes_in_extent
from saskan_grid.infrastructure.config.import_config import load_land_water_settings
from saskan_grid.infrastructure.importers.files import (
    IMPORTS_DIR,
    replace_layers,
    run_command,
    write_report,
)
from saskan_grid.infrastructure.importers.land_water import (
    merge,
    rounded,
    surface_for,
    tile_fractions,
    water_mask,
)
from saskan_grid.infrastructure.importers.layer_writer import layer_toml
from saskan_grid.infrastructure.importers.report import (
    ImportSummary,
    preview_image,
    report_markdown,
)
from saskan_grid.infrastructure.importers.settings import LandWaterSettings

FRACTION_LAYER = "water_fraction"
SURFACE_LAYER = "surface"
REPORT_FILE = "land_water.md"
PREVIEW_FILE = "land_water_mask.png"


def run(
    folder: Path,
    load: Callable[[], Dataset],
    settings: LandWaterSettings,
    dry_run: bool = False,
) -> ImportSummary:
    """
    Import land and water into a dataset folder.

    Args:
        folder: The dataset folder; its parent is the map data root.
        load: Loads the dataset from the folder; called again after writing
            to check the new files.
        settings: The import settings.
        dry_run: If True, write only the report and preview.

    Raises:
        ValueError: If the dataset has no underlay image, cannot be loaded,
            or would not load after the import (its files are then restored).
    """
    dataset = load()
    source, alignment, image = _underlay(folder, dataset)
    mask = water_mask(image, settings.mask)
    tiles = hexes_in_extent(dataset.spec, dataset.extent)
    fractions = _rounded_fractions(
        tile_fractions(mask, alignment, dataset.spec, tiles), settings
    )
    surfaces = {
        tile: surface_for(fraction, settings.surface)
        for tile, fraction in fractions.items()
    }
    files, conflicts = _layer_files(dataset, source, fractions, surfaces)
    summary = ImportSummary(
        dataset=folder.name,
        source=source,
        image=alignment,
        tiles=len(tiles),
        surfaces=surfaces,
        conflicts=conflicts,
        dry_run=dry_run,
        changed=_changed(dataset, source, surfaces),
    )
    if not dry_run:
        replace_layers(folder, files, load)
    write_report(
        folder,
        {
            REPORT_FILE: report_markdown(summary, settings),
            PREVIEW_FILE: preview_image(
                image, mask, settings.preview_width_px, settings.preview_colours
            ),
        },
    )
    return summary


def _changed(dataset: Dataset, source: str, surfaces: dict[HexCoord, str]) -> int:
    """Return how many tiles' surface differs from the source's last import."""
    layer = dataset.layers.get(SURFACE_LAYER)
    before = {
        tile: record.value
        for record in (layer.records if layer is not None else ())
        if record.source == source
        for tile in record.tiles
    }
    return sum(
        1
        for tile, value in surfaces.items()
        if tile in before and before[tile] != value
    )


def _rounded_fractions(
    fractions: dict[HexCoord, float], settings: LandWaterSettings
) -> dict[HexCoord, float]:
    step = settings.surface.fraction_step
    return {tile: rounded(fraction, step) for tile, fraction in fractions.items()}


def _underlay(
    folder: Path, dataset: Dataset
) -> tuple[str, ImageAlignment, Image.Image]:
    """Return the underlay source id, its alignment and its image, as RGB."""
    alignment = dataset.underlay_image
    if dataset.underlay is None or alignment is None:
        raise ValueError(f"{folder}: the dataset names no underlay image")
    try:
        with Image.open(folder.parent / alignment.file) as opened:
            return dataset.underlay, alignment, opened.convert("RGB")
    except OSError as exc:
        raise ValueError(f"{folder}: cannot read {alignment.file}: {exc}") from exc


def _layer_files(
    dataset: Dataset,
    source: str,
    fractions: dict[HexCoord, float],
    surfaces: dict[HexCoord, str],
) -> tuple[dict[str, str], dict[str, tuple[HexCoord, ...]]]:
    """Return the new text of each layer file, and each layer's conflicts."""
    header = (
        f"Imported from {source} by saskan-import-land-water (DD-012).",
        "A re-import replaces only that source's records; others are kept.",
    )
    imported: dict[str, dict[HexCoord, LayerValue]] = {
        FRACTION_LAYER: dict(fractions),
        SURFACE_LAYER: dict(surfaces),
    }
    files: dict[str, str] = {}
    conflicts: dict[str, tuple[HexCoord, ...]] = {}
    for name, values in imported.items():
        merged = merge(dataset.layers.get(name), values, source)
        files[name] = layer_toml(
            name, dataset.spec.level, merged.records, source, header
        )
        conflicts[name] = merged.conflicts
    return files, conflicts


def main(argv: Sequence[str] | None = None) -> int:
    """Run the import from the command line; return the exit status."""
    done = run_command(
        "saskan-import-land-water",
        "Import land and water from the dataset's underlay image.",
        argv,
        lambda folder, load, args: run(
            folder, load, load_land_water_settings(), args.dry_run
        ),
    )
    if done is None:
        return 1
    folder, summary = done
    imports = folder / IMPORTS_DIR
    print(f"{len(summary.surfaces)} tiles imported into {folder}")
    print(f"report: {imports / REPORT_FILE}")
    print(f"preview: {imports / PREVIEW_FILE}")
    return 0
