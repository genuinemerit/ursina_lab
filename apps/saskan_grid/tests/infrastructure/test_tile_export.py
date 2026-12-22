"""Tests for copying collected tiles out of the app (DD-015 D13, D14)."""

import datetime
import sys
from pathlib import Path

import pytest

from saskan_grid.data.repositories.toml_text import tile_lines
from saskan_grid.domain.models import HexCoord
from saskan_grid.infrastructure import tile_export
from saskan_grid.infrastructure.tile_export import (
    EXPORT_FILE,
    IMPORTS_DIR,
    TileExporter,
    collected_toml,
    copy_to_clipboard,
)

TILES = [HexCoord.from_axial(q, 0) for q in range(10)]


def test_tile_lines() -> None:
    """Eight per line, then the rest; an empty list still closes."""
    lines = tile_lines(TILES)
    assert lines[0] == "tiles = ["
    assert lines[1].count("[") == 8 and lines[2].count("[") == 2
    assert lines[-1] == "]"
    assert tile_lines([]) == ["tiles = [", "]"]


def test_collected_toml() -> None:
    """A header names the count, dataset, level and date."""
    text = collected_toml(TILES, "scratch", "L0", datetime.date(2026, 12, 22))
    assert text.splitlines()[0] == "# 10 tiles from scratch (L0), collected 2026-12-22"
    assert text.endswith("]\n")


def test_export(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The file is written (and replaced), the text printed, the clipboard fed."""
    folder = tmp_path / "scratch"
    clip = tmp_path / "clip.txt"
    command = (
        sys.executable,
        "-c",
        f"import sys; open({str(clip)!r}, 'w').write(sys.stdin.read())",
    )
    export = TileExporter(folder, "L0", command)
    report = export(TILES[:2])
    path = folder / IMPORTS_DIR / EXPORT_FILE
    text = path.read_text("utf-8")
    assert "# 2 tiles from scratch (L0)" in text
    assert clip.read_text("utf-8") == text
    assert report.endswith("copied to the clipboard")
    out = capsys.readouterr().out
    assert "[0, 0], [1, 0]," in out and str(path) in out
    export(TILES[:1])
    assert path.read_text("utf-8").startswith("# 1 tile from")


def test_clipboard_failures(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A missing, failing or slow command is reported, never raised."""
    assert copy_to_clipboard("x", ()) == "no clipboard command set"
    assert "not found" in copy_to_clipboard("x", ("no-such-clipboard-tool",))
    failing = (sys.executable, "-c", "raise SystemExit(3)")
    assert copy_to_clipboard("x", failing) == "clipboard command failed (exit 3)"
    slow = (sys.executable, "-c", "import time; time.sleep(30)")
    monkeypatch.setattr(tile_export, "CLIPBOARD_TIMEOUT_S", 0.2)
    assert copy_to_clipboard("x", slow) == "clipboard command timed out"
    assert not list(tmp_path.iterdir())
