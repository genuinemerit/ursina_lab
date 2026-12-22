"""Tests for the land/water import command (DD-012 D6–D10)."""

from collections.abc import Callable
from pathlib import Path

import pytest
from PIL import Image

from saskan_grid.data.repositories import load_dataset
from saskan_grid.domain.models import Dataset, GridSpec, HexCoord, Registry
from saskan_grid.domain.services.politics import value_on_day
from saskan_grid.infrastructure import map_data
from saskan_grid.infrastructure.config.app_config import AppConfig
from saskan_grid.infrastructure.importers.files import IMPORTS_DIR
from saskan_grid.infrastructure.importers.run_land_water import (
    PREVIEW_FILE,
    REPORT_FILE,
    main,
    run,
)

from .conftest import DATASET, SETTINGS, half_map

HAND = """layer = "surface"
grid = "L0"
source = "source.hand"

[[records]]
tiles = [[0, 0]]
value = "water"
"""


def loader(folder: Path, registry: Registry) -> Callable[[], Dataset]:
    """Return a loader for the dataset folder."""
    return lambda: load_dataset(folder, registry, lambda _: GridSpec("L0", 40.0))


def test_import(map_root: Path, registry: Registry) -> None:
    """Both layers are filled, sourced from the image, and reload."""
    folder = map_root / "test"
    summary = run(folder, loader(folder, registry), SETTINGS)
    dataset = loader(folder, registry)()
    surface = dataset.layers["surface"]
    assert {record.source for record in surface.records} == {"source.map"}
    assert value_on_day(surface, HexCoord(-2, 1, 1), 0) == "water"
    assert value_on_day(surface, HexCoord(2, -1, -1), 0) == "land"
    assert value_on_day(dataset.layers["water_fraction"], HexCoord(0, 0, 0), 0) == 0.5
    assert summary.off_image == 0
    assert len(summary.surfaces) == summary.tiles
    assert (folder / IMPORTS_DIR / REPORT_FILE).exists()
    assert (folder / IMPORTS_DIR / PREVIEW_FILE).exists()


def test_reimport_identical(map_root: Path, registry: Registry) -> None:
    """Running twice gives identical files."""
    folder = map_root / "test"
    run(folder, loader(folder, registry), SETTINGS)
    first = (folder / "layers" / "surface.toml").read_text("utf-8")
    run(folder, loader(folder, registry), SETTINGS)
    assert (folder / "layers" / "surface.toml").read_text("utf-8") == first


def test_changed_since_last_import(map_root: Path, registry: Registry) -> None:
    """A re-import counts the tiles whose surface changed (DD-018 D4)."""
    folder = map_root / "test"
    run(folder, loader(folder, registry), SETTINGS)
    half_map().transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(map_root / "map.png")
    summary = run(folder, loader(folder, registry), SETTINGS)
    assert summary.changed > 0
    assert run(folder, loader(folder, registry), SETTINGS).changed == 0


def test_ignore_box(map_root: Path, registry: Registry) -> None:
    """Pixels in an ignore box are left out; a wholly ignored tile gets none."""
    folder = map_root / "test"
    sources = (folder / "sources.toml").read_text("utf-8")
    (folder / "sources.toml").write_text(
        sources.replace(
            "origin_px = [100, 50]",
            "origin_px = [100, 50]\nignore_px = [[0, 0, 100, 100]]",
        ),
        "utf-8",
    )
    summary = run(folder, loader(folder, registry), SETTINGS)
    assert summary.image.ignore_px == ((0, 0, 100, 100),)
    assert summary.off_image > 0
    fractions = loader(folder, registry)().layers["water_fraction"]
    assert value_on_day(fractions, HexCoord(0, 0, 0), 0) == 0.0
    assert value_on_day(fractions, HexCoord(-2, 1, 1), 0) is None


def test_hand_edit_kept(map_root: Path, registry: Registry) -> None:
    """A record from another source survives and is reported."""
    folder = map_root / "test"
    (folder / "layers" / "surface.toml").write_text(HAND, "utf-8")
    summary = run(folder, loader(folder, registry), SETTINGS)
    surface = loader(folder, registry)().layers["surface"]
    assert value_on_day(surface, HexCoord(0, 0, 0), 0) == "water"
    assert summary.conflicts["surface"] == (HexCoord(0, 0, 0),)
    assert "[0, 0]" in (folder / IMPORTS_DIR / REPORT_FILE).read_text("utf-8")


def test_dry_run(map_root: Path, registry: Registry) -> None:
    """A dry run writes the report and preview only."""
    folder = map_root / "test"
    run(folder, loader(folder, registry), SETTINGS, dry_run=True)
    assert not list((folder / "layers").iterdir())
    assert (folder / IMPORTS_DIR / PREVIEW_FILE).exists()


def test_no_underlay(map_root: Path, registry: Registry) -> None:
    """A dataset with no underlay is refused."""
    folder = map_root / "test"
    (folder / "dataset.toml").write_text(
        DATASET.replace('underlay = "source.map"\n', ""), "utf-8"
    )
    with pytest.raises(ValueError, match="names no underlay image"):
        run(folder, loader(folder, registry), SETTINGS)


def test_unreadable_image(map_root: Path, registry: Registry) -> None:
    """An image that cannot be read is refused."""
    folder = map_root / "test"
    (map_root / "map.png").write_text("not a png", "utf-8")
    with pytest.raises(ValueError, match="cannot read map.png"):
        run(folder, loader(folder, registry), SETTINGS)


def test_restored_on_failure(map_root: Path, registry: Registry) -> None:
    """If the new files do not load, the old ones are put back."""
    folder = map_root / "test"
    (folder / "layers" / "surface.toml").write_text(HAND, "utf-8")
    good = loader(folder, registry)
    calls = []

    def flaky() -> Dataset:
        calls.append(1)
        if len(calls) > 1:
            raise ValueError("broken")
        return good()

    with pytest.raises(ValueError, match="did not load; restored: broken"):
        run(folder, flaky, SETTINGS)
    assert (folder / "layers" / "surface.toml").read_text("utf-8") == HAND
    assert not (folder / "layers" / "water_fraction.toml").exists()


class TestMain:
    """The command line."""

    @pytest.fixture(autouse=True)
    def app(self, map_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Point app.toml at the test map data, with dataset 'other'."""
        monkeypatch.setattr(
            map_data,
            "load_app_config",
            lambda _=None: AppConfig(map_data_root=map_root, dataset="other"),
        )

    def test_dry_run(self, map_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """--dataset picks the folder; --dry-run leaves layers alone."""
        assert main(["--dataset", "test", "--dry-run"]) == 0
        assert not list((map_root / "test" / "layers").iterdir())
        assert "tiles imported into" in capsys.readouterr().out

    def test_error(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Errors are printed and give status 1."""
        assert main([]) == 1
        assert capsys.readouterr().err.startswith("saskan-import-land-water: ")
