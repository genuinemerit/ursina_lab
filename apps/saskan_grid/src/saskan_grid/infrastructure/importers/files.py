"""
Shared parts of the import commands (DD-012 D6, DD-018 D7): the command
line, and writing an import's files safely.

Layer files are written, then the dataset is reloaded to check them; if it no
longer loads, the old files are put back. Reports and previews go to the
dataset's ``imports/`` folder.
"""

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TypeVar

from PIL import Image

from saskan_grid.domain.models.catalog import PixelBox
from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.infrastructure.map_data import dataset_folder, load_configured_dataset

Summary = TypeVar("Summary")

IMPORTS_DIR = "imports"


def replace_layers(
    folder: Path, files: dict[str, str], check: Callable[[], object]
) -> None:
    """
    Write the layer files, check them, and restore the old ones on failure.

    Raises:
        ValueError: If ``check`` raises it; the old files are back by then.
    """
    layers = folder / "layers"
    old = {
        name: (
            (layers / f"{name}.toml").read_text(encoding="utf-8")
            if (layers / f"{name}.toml").exists()
            else None
        )
        for name in files
    }
    for name, content in files.items():
        (layers / f"{name}.toml").write_text(content, encoding="utf-8")
    try:
        check()
    except ValueError as exc:
        for name, previous in old.items():
            path = layers / f"{name}.toml"
            if previous is None:
                path.unlink()
            else:
                path.write_text(previous, encoding="utf-8")
        raise ValueError(f"the imported layers did not load; restored: {exc}") from exc


def write_report(folder: Path, files: Mapping[str, str | Image.Image]) -> None:
    """Write report texts and preview images to the dataset's imports folder."""
    imports = folder / IMPORTS_DIR
    imports.mkdir(exist_ok=True)
    for name, content in files.items():
        if isinstance(content, str):
            (imports / name).write_text(content, encoding="utf-8")
        else:
            content.save(imports / name, optimize=True)


def run_command(
    prog: str,
    description: str,
    argv: Sequence[str] | None,
    importer: Callable[[Path, Callable[[], Dataset], argparse.Namespace], Summary],
    *,
    settings_help: str | None = None,
) -> tuple[Path, Summary] | None:
    """
    Run an import command: parse its line, find the dataset folder, call the
    importer with the folder, a loader and the parsed arguments (``dry_run``,
    and ``settings`` when settings_help is given).

    Returns:
        The folder and the importer's summary, or None after printing the
        error, prefixed with the command name, to stderr.
    """
    args = import_arguments(prog, description, argv, settings_help)
    try:
        folder = dataset_folder(dataset=args.dataset)
        summary = importer(
            folder, lambda: load_configured_dataset(dataset=args.dataset), args
        )
    except ValueError as exc:
        print(f"{prog}: {exc}", file=sys.stderr)
        return None
    return folder, summary


def import_arguments(
    prog: str,
    description: str,
    argv: Sequence[str] | None = None,
    settings_help: str | None = None,
) -> argparse.Namespace:
    """
    Parse an import command's line: ``[--dataset NAME] [--dry-run]``, and
    ``[--settings NAME]`` when settings_help is given (DD-019 D1).
    """
    parser = argparse.ArgumentParser(prog=prog, description=description)
    parser.add_argument(
        "--dataset", help="dataset folder name (default: the one app.toml names)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="write only the report and preview; change no layer file",
    )
    if settings_help is not None:
        parser.add_argument("--settings", help=settings_help)
    return parser.parse_args(argv)


def boxes_text(boxes: Sequence[PixelBox]) -> str:
    """
    Return ignore boxes for a report.

    Example:
        >>> boxes_text([(1, 2, 3, 4)]), boxes_text([])
        ('[1, 2, 3, 4]', 'none')
    """
    return ", ".join(str(list(box)) for box in boxes) or "none"
