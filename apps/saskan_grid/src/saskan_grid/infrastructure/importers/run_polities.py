"""
The polity border import command (DD-018 D7, DD-019):
``poetry run saskan-import-polities [--dataset NAME] [--settings NAME] [--dry-run]``.

Compares the lands map (a source named in the settings, by default
``import_polities.toml``) with the dataset's underlay, fills each polity's
area from its seeds, gives each tile its majority polity in the ``polity``
layer, and writes the report and preview to ``imports/``, named after the
settings file. Records from other sources are kept, unless the import
refines them (a region within a land, DD-019 D2). The new layer file is
checked by reloading the dataset; if that fails, the old one is put back.
"""

import argparse
import dataclasses
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.layer import LayerRecord
from saskan_grid.domain.services.layout import hexes_in_extent
from saskan_grid.domain.services.politics import POLITY_LAYER
from saskan_grid.infrastructure.config.import_config import (
    POLITY_CONFIG_NAME,
    load_land_water_settings,
    load_polity_settings,
    polity_settings_path,
)
from saskan_grid.infrastructure.importers.files import (
    IMPORTS_DIR,
    replace_layers,
    run_command,
    write_report,
)
from saskan_grid.infrastructure.importers.land_water import merge, water_mask
from saskan_grid.infrastructure.importers.layer_writer import layer_toml
from saskan_grid.infrastructure.importers.pixels import kept_pixels
from saskan_grid.infrastructure.importers.polities import (
    Canvas,
    Fill,
    TileResult,
    barriers,
    fill,
    line_mask,
    polity_judge,
    tile_polities,
)
from saskan_grid.infrastructure.importers.polity_report import (
    PolityImport,
    preview_image,
    report_markdown,
)
from saskan_grid.infrastructure.importers.settings import MaskSettings, PolitySettings

REPORT_FILE = "polities.md"
PREVIEW_FILE = "polities_preview.png"


@dataclass(frozen=True, slots=True)
class PolityFiles:
    """
    The settings file an import used, and the names of its report files.

    Attributes:
        settings: The settings file, as the report shows it.
        report: The report's file name in ``imports/``.
        preview: The preview's file name in ``imports/``.
    """

    settings: str
    report: str
    preview: str


DEFAULT_FILES = PolityFiles(
    f"{POLITY_CONFIG_NAME} (packaged)", REPORT_FILE, PREVIEW_FILE
)


def polity_files(path: Path | None) -> PolityFiles:
    """
    Return the files for a settings file: the report is named after it,
    less its ``import_`` prefix (DD-019 D1).

    Example:
        >>> polity_files(Path("config/import_polities_regions.toml")).report
        'polities_regions.md'
        >>> polity_files(None) == DEFAULT_FILES
        True
    """
    if path is None:
        return DEFAULT_FILES
    stem = path.stem.removeprefix("import_")
    return PolityFiles(str(path), f"{stem}.md", f"{stem}_preview.png")


# pylint: disable-next=too-many-arguments
def run(
    folder: Path,
    load: Callable[[], Dataset],
    settings: PolitySettings,
    water: MaskSettings,
    *,
    dry_run: bool = False,
    files: PolityFiles = DEFAULT_FILES,
) -> PolityImport:
    """
    Import polity areas into a dataset folder.

    Args:
        folder: The dataset folder; its parent is the map data root.
        load: Loads the dataset from the folder; called again after writing
            to check the new file.
        settings: The polity import settings.
        water: The water mask settings (from the land/water import).
        dry_run: If True, write only the report and preview.
        files: The settings file, for the report, and the report file names.

    Raises:
        ValueError: If the dataset has no underlay image, the lands source is
            missing or a different size, a seed names an unknown polity or
            is badly placed, or the dataset would not load after the import
            (the old file is then restored).
    """
    dataset = load()
    inputs = _inputs(folder, dataset, settings)
    lines = line_mask(inputs.lands, inputs.underlay, settings.lines)
    filled = _fill(inputs, lines, settings, water)
    polities = [seed.polity for seed in settings.seeds]
    tiles = hexes_in_extent(dataset.spec, dataset.extent)
    result = tile_polities(
        filled,
        polities,
        Canvas(inputs.alignment, dataset.spec, settings.scale, inputs.keep),
        tiles,
        settings.min_land_share,
    )
    merged = merge(
        dataset.layers.get(POLITY_LAYER),
        {tile: found.polity for tile, found in result.assigned.items()},
        settings.source,
        polity_judge(dataset.polities),
    )
    summary = PolityImport(
        dataset=folder.name,
        source=settings.source,
        images=(inputs.alignment.file, inputs.underlay_file),
        ignore_px=inputs.alignment.ignore_px,
        tiles=len(tiles),
        result=TileResult(
            {
                tile: found
                for tile, found in result.assigned.items()
                if tile not in merged.held or tile in merged.refined
            },
            result.unreached,
            result.from_neighbours,
        ),
        merged=merged,
        dry_run=dry_run,
    )
    if not dry_run:
        _write_layer(folder, dataset, merged.records, settings.source, load)
    write_report(
        folder,
        {
            files.report: report_markdown(summary, settings, files.settings),
            files.preview: preview_image(
                inputs.underlay, filled, lines, polities, settings
            ),
        },
    )
    return summary


def _write_layer(
    folder: Path,
    dataset: Dataset,
    records: Sequence[LayerRecord],
    source: str,
    load: Callable[[], Dataset],
) -> None:
    """
    Write the polity layer file, and check it loads. Records are sorted by
    source, then value, so the file is the same whichever import ran last.
    """
    header = (
        "Imported by saskan-import-polities (DD-018, DD-019), one or more sources.",
        "A re-import replaces its own source's records and keeps the others,",
        "except where it refines them (a region within its land).",
    )
    ordered = tuple(
        sorted(records, key=lambda record: (record.source, str(record.value)))
    )
    text = layer_toml(POLITY_LAYER, dataset.spec.level, ordered, source, header)
    replace_layers(folder, {POLITY_LAYER: text}, load)


@dataclass(frozen=True, slots=True)
class _Inputs:
    """
    The two images and how pixels are counted.

    Attributes:
        alignment: The lands map's alignment, with the ignore boxes of both
            images.
        lands: The lands map, as RGB.
        underlay: The underlay, as RGB.
        underlay_file: The underlay file, relative to the map data root.
        keep: The kept-pixels mask at the working size, or None.
    """

    alignment: ImageAlignment
    lands: Image.Image
    underlay: Image.Image
    underlay_file: str
    keep: Image.Image | None


def _inputs(folder: Path, dataset: Dataset, settings: PolitySettings) -> _Inputs:
    """Read and check both images and the seeds' polities."""
    under, underlay = _image(folder, dataset, dataset.underlay, "underlay")
    alignment, lands = _image(folder, dataset, settings.source, "lands map")
    if lands.size != underlay.size:
        raise ValueError(
            f"{folder}: the lands map is {lands.size[0]} x {lands.size[1]} but "
            f"the underlay is {underlay.size[0]} x {underlay.size[1]}"
        )
    for seed in settings.seeds:
        if seed.polity not in dataset.polities.polities:
            raise ValueError(f"{folder}: seed {seed.polity} is not in polities.toml")
    ignore = alignment.ignore_px + tuple(
        box for box in under.ignore_px if box not in alignment.ignore_px
    )
    alignment = dataclasses.replace(alignment, ignore_px=ignore)
    keep = kept_pixels(alignment, _working_size(lands, settings.scale), settings.scale)
    return _Inputs(alignment, lands, underlay, under.file, keep)


def _working_size(image: Image.Image, scale: float) -> tuple[int, int]:
    return round(image.width * scale), round(image.height * scale)


def _fill(
    inputs: _Inputs, lines: Image.Image, settings: PolitySettings, water: MaskSettings
) -> Fill:
    """Build the barriers and fill each seed's area."""
    barrier = barriers(
        lines,
        water_mask(inputs.underlay, water),
        inputs.keep,
        _working_size(inputs.lands, settings.scale),
        round(settings.lines.edge_px * settings.scale),
    )
    return fill(barrier, settings.seeds, settings.scale)


def _image(
    folder: Path, dataset: Dataset, source_id: str | None, role: str
) -> tuple[ImageAlignment, Image.Image]:
    """Return an image source's alignment and its image, as RGB."""
    source = dataset.sources.get(source_id) if source_id is not None else None
    if source is None or source.image is None:
        raise ValueError(f"{folder}: no {role} image source ({source_id})")
    try:
        with Image.open(folder.parent / source.image.file) as opened:
            return source.image, opened.convert("RGB")
    except OSError as exc:
        raise ValueError(f"{folder}: cannot read {source.image.file}: {exc}") from exc


def main(argv: Sequence[str] | None = None) -> int:
    """Run the import from the command line; return the exit status."""
    files = DEFAULT_FILES

    def importer(
        folder: Path, load: Callable[[], Dataset], args: argparse.Namespace
    ) -> PolityImport:
        nonlocal files
        path = polity_settings_path(args.settings)
        files = polity_files(path)
        return run(
            folder,
            load,
            load_polity_settings(path),
            load_land_water_settings().mask,
            dry_run=args.dry_run,
            files=files,
        )

    done = run_command(
        "saskan-import-polities",
        "Import polity areas from a map of borders into a dataset.",
        argv,
        importer,
        settings_help=(
            "settings file: a name in infrastructure/config/ (.toml optional) "
            f"or a path (default: {POLITY_CONFIG_NAME})"
        ),
    )
    if done is None:
        return 1
    folder, summary = done
    imports = folder / IMPORTS_DIR
    print(f"{len(summary.result.assigned)} tiles given a polity in {folder}")
    merged = summary.merged
    if merged.refined or merged.conflicts or merged.uncovered:
        print(
            f"{len(merged.refined)} refined from other sources, "
            f"{len(merged.conflicts)} conflict(s), "
            f"{len(merged.uncovered)} no longer covered"
        )
    print(f"report: {imports / files.report}")
    print(f"preview: {imports / files.preview}")
    return 0
