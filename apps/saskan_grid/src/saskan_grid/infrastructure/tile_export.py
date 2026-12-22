"""
Copying collected tiles out of the app (DD-015 D13, D14).

The list is written as a header comment and a ``tiles = [...]`` array laid
out like the layer files. It is printed, written to the dataset's
``imports/collected_tiles.toml`` and sent to the clipboard command from
``app.toml``; if the command fails, the file and the terminal still have it.
"""

import datetime
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from saskan_grid.data.repositories.toml_text import tile_lines
from saskan_grid.domain.models.hex_coord import HexCoord

EXPORT_FILE = "collected_tiles.toml"
IMPORTS_DIR = "imports"
CLIPBOARD_TIMEOUT_S = 5.0


def collected_toml(
    tiles: Sequence[HexCoord], dataset: str, level: str, day: datetime.date
) -> str:
    """
    Return the text to paste: a header line and the tiles, as given.

    Example:
        >>> print(collected_toml(
        ...     [HexCoord(0, 0, 0)], "scratch", "L0", datetime.date(2026, 12, 22)
        ... ), end="")
        # 1 tile from scratch (L0), collected 2026-12-22
        tiles = [
            [0, 0],
        ]
    """
    header = (
        f"# {_count(len(tiles))} from {dataset} ({level}), collected {day.isoformat()}"
    )
    return "\n".join([header, *tile_lines(tiles)]) + "\n"


@dataclass(frozen=True, slots=True)
class TileExporter:
    """
    Sends collected tiles to the file, the terminal and the clipboard.

    Attributes:
        folder: The dataset folder; the file goes in its imports folder.
        level: Grid level of the tiles, e.g. "L0".
        clipboard: Command that reads the text on standard input; empty to
            skip the clipboard.
    """

    folder: Path
    level: str
    clipboard: tuple[str, ...]

    def __call__(self, tiles: Sequence[HexCoord]) -> str:
        """Export the tiles; return a one-line report for the terminal."""
        text = collected_toml(
            tiles, self.folder.name, self.level, datetime.date.today()
        )
        path = self.folder / IMPORTS_DIR / EXPORT_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(text, end="")
        clipboard = copy_to_clipboard(text, self.clipboard)
        report = f"{_count(len(tiles))} written to {path}; {clipboard}"
        print(report)
        return report


def _count(number: int) -> str:
    return f"{number} tile" if number == 1 else f"{number} tiles"


def copy_to_clipboard(text: str, command: Sequence[str]) -> str:
    """
    Run the clipboard command with the text on its standard input.

    Returns what happened, in words; never raises. Output is discarded: a
    command such as xclip stays running to serve the clipboard and must not
    hold a pipe open.
    """
    if not command:
        return "no clipboard command set"
    try:
        subprocess.run(
            list(command),
            input=text.encode("utf-8"),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=CLIPBOARD_TIMEOUT_S,
            check=True,
        )
    except FileNotFoundError:
        return f"clipboard command {command[0]!r} not found"
    except subprocess.CalledProcessError as exc:
        return f"clipboard command failed (exit {exc.returncode})"
    except subprocess.TimeoutExpired:
        return "clipboard command timed out"
    return "copied to the clipboard"
