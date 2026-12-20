"""
The ``saskan-check-data`` command (DD-013 D6–D9): load datasets without the
3D app and report, for each, a summary or the first problem found.

    poetry run saskan-check-data                    # every dataset folder
    poetry run saskan-check-data --dataset testbed  # one

Exit code 0 when every dataset loads, 1 otherwise. Missing glossary tags are
warnings and never fail the check.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from saskan_grid.data.repositories.glossary_repository import load_glossary
from saskan_grid.infrastructure.config.app_config import load_app_config
from saskan_grid.infrastructure.data_check import (
    dataset_report,
    error_text,
    report_text,
)
from saskan_grid.infrastructure.map_data import load_configured_dataset

DATASET_FILE = "dataset.toml"


def dataset_names(root: Path) -> tuple[str, ...]:
    """Return the dataset folders under the map data root, sorted."""
    return tuple(
        sorted(
            folder.name
            for folder in root.iterdir()
            if (folder / DATASET_FILE).is_file()
        )
    )


def check(
    app_config: Path | None = None, dataset: str | None = None
) -> tuple[str, bool]:
    """
    Check one dataset, or every dataset folder, as app.toml configures them.

    Args:
        app_config: Another app.toml to use instead of the packaged one.
        dataset: One dataset folder to check; all of them if None.

    Returns:
        The report text and whether every dataset loaded.
    """
    try:
        settings = load_app_config(app_config)
        glossary = load_glossary(settings.glossary_path)
    except ValueError as exc:
        return error_text("settings", exc), False
    root = settings.map_data_root
    if dataset is None:
        names = dataset_names(root)
        if not names:
            return f"no dataset folders (with {DATASET_FILE}) in {root}", False
    elif not (root / dataset / DATASET_FILE).is_file():
        return f"{dataset}: ERROR\n  no {DATASET_FILE} in {root / dataset}", False
    else:
        names = (dataset,)
    texts: list[str] = []
    passed = True
    for name in names:
        try:
            loaded = load_configured_dataset(app_config, dataset=name)
        except ValueError as exc:
            texts.append(error_text(name, exc))
            passed = False
            continue
        texts.append(report_text(name, dataset_report(loaded, glossary)))
    return "\n\n".join(texts), passed


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(
        prog="saskan-check-data",
        description="Load map datasets and report what they hold or what is wrong.",
    )
    parser.add_argument(
        "--dataset", help="check this dataset folder only (default: all of them)"
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the check; return the exit code."""
    args = parse_args(argv)
    text, passed = check(dataset=args.dataset)
    print(text, file=sys.stdout if passed else sys.stderr)
    return 0 if passed else 1
