"""Tests for the polity border import command and its report (DD-018 D7, D8)."""

import dataclasses
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from PIL import Image

from saskan_grid.data.repositories import load_dataset, load_registry
from saskan_grid.domain.models import Dataset, GridSpec, HexCoord, Registry
from saskan_grid.domain.models.layer import LayerRecord
from saskan_grid.domain.services.politics import value_on_day
from saskan_grid.infrastructure import map_data
from saskan_grid.infrastructure.config.app_config import APP_DIR, AppConfig
from saskan_grid.infrastructure.importers.files import IMPORTS_DIR
from saskan_grid.infrastructure.importers.land_water import Merged
from saskan_grid.infrastructure.importers.polities import (
    Fill,
    TilePolity,
    TileResult,
)
from saskan_grid.infrastructure.importers.polity_report import (
    PolityImport,
    preview_image,
    report_markdown,
)
from saskan_grid.infrastructure.importers.run_polities import (
    PREVIEW_FILE,
    REPORT_FILE,
    main,
    run,
)
from saskan_grid.infrastructure.importers.settings import (
    LineSettings,
    PolitySettings,
    Seed,
)

from .conftest import DATASET, LAND_RGB, MASK, SOURCES, WATER_RGB

LINE_RGB = (60, 55, 40)
SETTINGS = PolitySettings(
    source="source.lands",
    scale=1.0,
    lines=LineSettings(darker_by=30, value_max=120, close_px=1, edge_px=2),
    min_land_share=0.05,
    review_below=0.7,
    seeds=(Seed("land.west", ((50, 50),)), Seed("land.east", ((140, 50),))),
    preview_width_px=100,
    preview_colours=16,
)
LANDS_SOURCE = """
[[sources]]
id = "source.lands"
name = "source.lands.name"
date = "2026-12-22"

[sources.image]
file = "lands.png"
width_px = 200
height_px = 100
km_per_px = 1.0
origin_px = [100, 50]
ignore_px = [[0, 0, 10, 10]]
"""
POLITIES = """
[[polities]]
id = "land.west"
level = "land"
boundary = "firm"
names = [{ name = "land.west.name" }]

[[polities]]
id = "land.east"
level = "land"
boundary = "firm"
names = [{ name = "land.east.name" }]
"""
HAND = """layer = "polity"
grid = "L0"
source = "source.hand"

[[records]]
tiles = [[-2, 1]]
value = "land.east"
"""
WEST, MIDDLE, EAST = HexCoord(-2, 1, 1), HexCoord(0, 0, 0), HexCoord(2, -1, -1)
HELD_WEST = LayerRecord((WEST,), "land.west", "source.hand")
HELD_EAST = LayerRecord((EAST,), "land.east", "source.hand")


@pytest.fixture(name="root")
def fixture_root(map_root: Path) -> Path:
    """The importer map root, plus a lands map, polities and a polity layer."""
    underlay = Image.new("RGB", (200, 100), LAND_RGB)
    underlay.paste(WATER_RGB, (180, 0, 200, 100))
    underlay.save(map_root / "map.png")
    lands = underlay.copy()
    lands.paste(LINE_RGB, (99, 0, 102, 100))
    lands.save(map_root / "lands.png")
    shutil.copy(APP_DIR / "map_data" / "registry.toml", map_root / "registry.toml")
    folder = map_root / "test"
    (folder / "sources.toml").write_text(SOURCES + LANDS_SOURCE, "utf-8")
    (folder / "polities.toml").write_text(POLITIES, "utf-8")
    return map_root


@pytest.fixture(name="registry")
def fixture_registry(root: Path) -> Registry:
    """The registry with the polity layer."""
    return load_registry(root / "registry.toml")


def loader(folder: Path, registry: Registry) -> Callable[[], Dataset]:
    """Return a loader for the dataset folder."""
    return lambda: load_dataset(folder, registry, lambda _: GridSpec("L0", 40.0))


def test_import(root: Path, registry: Registry) -> None:
    """Tiles get the polity of their side; the split tile is up for review."""
    folder = root / "test"
    summary = run(folder, loader(folder, registry), SETTINGS, MASK)
    polity = loader(folder, registry)().layers["polity"]
    assert value_on_day(polity, WEST, 0) == "land.west"
    assert value_on_day(polity, EAST, 0) == "land.east"
    assert {record.source for record in polity.records} == {"source.lands"}
    assert summary.result.assigned[MIDDLE].purity < SETTINGS.review_below
    assert summary.ignore_px == ((0, 0, 10, 10),)
    report = (folder / IMPORTS_DIR / REPORT_FILE).read_text("utf-8")
    assert "## To review: purity below 0.7" in report
    assert (folder / IMPORTS_DIR / PREVIEW_FILE).exists()


def test_hand_record_kept(root: Path, registry: Registry) -> None:
    """A record from another source survives and is reported as a conflict."""
    folder = root / "test"
    (folder / "layers" / "polity.toml").write_text(HAND, "utf-8")
    summary = run(folder, loader(folder, registry), SETTINGS, MASK)
    polity = loader(folder, registry)().layers["polity"]
    assert value_on_day(polity, WEST, 0) == "land.east"
    assert summary.merged.conflicts == (WEST,)
    assert WEST not in summary.result.assigned


REGIONS = """
[[polities]]
id = "region.west_part"
level = "region"
boundary = "firm"
names = [{ name = "region.west_part.name" }]

[[memberships]]
child = "region.west_part"
parent = "land.west"
"""
REGIONS_SOURCE = LANDS_SOURCE.replace("source.lands", "source.regions")
REGION_SETTINGS = dataclasses.replace(
    SETTINGS,
    source="source.regions",
    seeds=(Seed("region.west_part", ((50, 50),)), Seed("land.east", ((140, 50),))),
)


@pytest.fixture(name="regions")
def fixture_regions(root: Path) -> Path:
    """The test folder with a region within land.west, and a regions map."""
    folder = root / "test"
    (folder / "polities.toml").write_text(POLITIES + REGIONS, "utf-8")
    (folder / "sources.toml").write_text(
        SOURCES + LANDS_SOURCE + REGIONS_SOURCE, "utf-8"
    )
    return folder


def values(folder: Path, registry: Registry) -> dict[HexCoord, object]:
    """Each tile's polity value."""
    layer = loader(folder, registry)().layers["polity"]
    return {tile: record.value for record in layer.records for tile in record.tiles}


class TestLevels:
    """A regions import refines a lands import (DD-019 D2)."""

    def test_lands_then_regions(self, regions: Path, registry: Registry) -> None:
        """West tiles move to the region; east tiles agree and stay."""
        load = loader(regions, registry)
        run(regions, load, SETTINGS, MASK)
        summary = run(regions, load, REGION_SETTINGS, MASK)
        polity = load().layers["polity"]
        assert value_on_day(polity, WEST, 0) == "region.west_part"
        assert WEST in summary.merged.refined
        assert EAST in summary.merged.agreed
        assert not summary.merged.conflicts
        assert WEST in summary.result.assigned
        assert EAST not in summary.result.assigned

    def test_order_does_not_matter(self, regions: Path, registry: Registry) -> None:
        """Either order, and a re-run, gives the same values."""
        load = loader(regions, registry)
        run(regions, load, SETTINGS, MASK)
        run(regions, load, REGION_SETTINGS, MASK)
        first = values(regions, registry)
        (regions / "layers" / "polity.toml").unlink()
        run(regions, load, REGION_SETTINGS, MASK)
        again = run(regions, load, SETTINGS, MASK)
        assert values(regions, registry) == first
        assert WEST in again.merged.narrower
        run(regions, load, SETTINGS, MASK)
        assert values(regions, registry) == first

    def test_uncovered(self, regions: Path, registry: Registry) -> None:
        """Tiles a shrunk import gave up are reported."""
        load = loader(regions, registry)
        run(regions, load, SETTINGS, MASK)
        run(regions, load, REGION_SETTINGS, MASK)
        east_only = dataclasses.replace(
            REGION_SETTINGS, seeds=(Seed("land.east", ((140, 50),)),)
        )
        summary = run(regions, load, east_only, MASK)
        assert WEST in summary.merged.uncovered
        assert WEST not in values(regions, registry)


def test_dry_run(root: Path, registry: Registry) -> None:
    """A dry run writes the report and preview only."""
    folder = root / "test"
    run(folder, loader(folder, registry), SETTINGS, MASK, dry_run=True)
    assert not list((folder / "layers").iterdir())
    assert (folder / IMPORTS_DIR / REPORT_FILE).exists()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"source": "source.hand"}, r"no lands map image source \(source.hand\)"),
        ({"source": "source.absent"}, r"no lands map image source \(source.absent\)"),
        ({"seeds": (Seed("land.north", ((50, 50),)),)}, "land.north is not in"),
    ],
)
def test_bad_settings(
    root: Path, registry: Registry, change: dict[str, object], message: str
) -> None:
    """An unknown source or polity is refused."""
    folder = root / "test"
    settings = dataclasses.replace(SETTINGS, **change)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match=message):
        run(folder, loader(folder, registry), settings, MASK)


def test_no_underlay(root: Path, registry: Registry) -> None:
    """A dataset with no underlay is refused."""
    folder = root / "test"
    (folder / "dataset.toml").write_text(
        DATASET.replace('underlay = "source.map"\n', ""), "utf-8"
    )
    with pytest.raises(ValueError, match=r"no underlay image source \(None\)"):
        run(folder, loader(folder, registry), SETTINGS, MASK)


def test_size_mismatch(root: Path, registry: Registry) -> None:
    """The lands map must be the underlay's size."""
    Image.new("RGB", (100, 50), LAND_RGB).save(root / "lands.png")
    folder = root / "test"
    with pytest.raises(ValueError, match="lands map is 100 x 50 but the underlay"):
        run(folder, loader(folder, registry), SETTINGS, MASK)


def test_unreadable(root: Path, registry: Registry) -> None:
    """An image that cannot be read is refused."""
    (root / "lands.png").write_text("not a png", "utf-8")
    folder = root / "test"
    with pytest.raises(ValueError, match="cannot read lands.png"):
        run(folder, loader(folder, registry), SETTINGS, MASK)


def make_summary(**changes: object) -> PolityImport:
    """A summary with one clean tile and one to review."""
    fields: dict[str, object] = {
        "dataset": "test",
        "source": "source.lands",
        "images": ("lands.png", "map.png"),
        "ignore_px": (),
        "tiles": 4,
        "result": TileResult(
            {WEST: TilePolity("land.west", 1.0), MIDDLE: TilePolity("land.east", 0.5)},
            (),
        ),
        "merged": Merged((), {}, ()),
        "dry_run": False,
    }
    fields.update(changes)
    return PolityImport(**fields)  # type: ignore[arg-type]


class TestReport:
    """The Markdown report."""

    def test_sections(self) -> None:
        """Settings, seeds, counts, review list; empty sections say None."""
        text = report_markdown(make_summary(), SETTINGS)
        assert text.startswith("# Polity border import: test\n")
        assert "- Ignored boxes (pixels): none" in text
        assert "- `land.west` at [50, 50]" in text
        assert "| `land.east` | 1 |\n| `land.west` | 1 |" in text
        assert "| no record (open sea, off the image) | 2 |" in text
        assert "- `land.east`: 1 tile(s)\n  `tiles = [[0, 0]]`" in text
        assert text.count("None.") == 5
        assert "- Settings:" not in text

    def test_lists(self) -> None:
        """Dry run, boxes, neighbours, unreached and conflicts are listed."""
        settings = dataclasses.replace(
            SETTINGS, seeds=(Seed("zone.isles", (), ((0, 0, 5, 5),)),)
        )
        text = report_markdown(
            make_summary(
                dry_run=True,
                result=TileResult(
                    {WEST: TilePolity("land.west", 0.9)}, (MIDDLE,), (EAST,)
                ),
                merged=Merged(
                    (),
                    {
                        WEST: (HELD_WEST, "land.east"),
                        EAST: (HELD_EAST, "region.east_part"),
                    },
                    (WEST,),
                    refined=(EAST,),
                    agreed=(MIDDLE,),
                    uncovered=(MIDDLE,),
                ),
            ),
            settings,
            "import_polities_regions.toml",
        )
        assert "as a dry run" in text
        assert "- `zone.isles` boxes [0, 0, 5, 5]" in text
        assert "## To review: purity below 0.7\n\nNone." in text
        assert "1 tile(s) no seed reached (usually under a label)" in text
        assert "`tiles = [[2, -1]]`" in text
        assert "1 tile(s), nothing imported (a record they already have" in text
        assert "- Settings: `import_polities_regions.toml`" in text
        assert "1 tile(s) kept from another source" in text
        assert (
            "- `land.west` → `land.east` (from `source.hand`): 1\n"
            "  `tiles = [[-2, 1]]`" in text
        )
        assert "- `land.east` → `region.east_part` (from `source.hand`): 1" in text
        assert "- 1 tile(s) already have this value" in text
        assert "| kept from other sources (see below) | 1 |" in text
        assert "| no record (open sea, off the image) | 2 |" in text
        assert "1 tile(s) this source held before now have no record" in text


def test_preview() -> None:
    """Areas in colour, scaled down to the preview width, with a palette."""
    labels = Image.new("L", (200, 100), 1)
    unreached = Image.new("L", (200, 100), 0)
    unreached.putpixel((5, 5), 255)
    lines = Image.new("L", (200, 100), 0)
    lines.paste(255, (99, 0, 101, 100))
    preview = preview_image(
        Image.new("RGB", (200, 100), LAND_RGB),
        Fill(labels, unreached),
        lines,
        ["land.west"],
        SETTINGS,
    )
    assert preview.size == (100, 50)
    assert preview.mode == "P"
    wide = dataclasses.replace(SETTINGS, preview_width_px=400)
    small = preview_image(
        Image.new("RGB", (200, 100)), Fill(labels, unreached), lines, ["a"], wide
    )
    assert small.size == (200, 100)


class TestMain:
    """The command line."""

    @pytest.fixture(autouse=True)
    def app(self, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Point app.toml at the test map data; use the test settings."""
        monkeypatch.setattr(
            map_data,
            "load_app_config",
            lambda _=None: AppConfig(map_data_root=root, dataset="other"),
        )
        monkeypatch.setattr(
            "saskan_grid.infrastructure.importers.run_polities.load_polity_settings",
            lambda _=None: SETTINGS,
        )

    def test_dry_run(self, root: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """--dataset picks the folder; --dry-run leaves layers alone."""
        assert main(["--dataset", "test", "--dry-run"]) == 0
        assert not list((root / "test" / "layers").iterdir())
        assert "tiles given a polity in" in capsys.readouterr().out

    def test_settings(self, root: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """--settings names the report after the settings file."""
        argv = ["--dataset", "test", "--dry-run", "--settings", "import_polities_x"]
        assert main(argv) == 0
        assert (root / "test" / IMPORTS_DIR / "polities_x.md").exists()
        assert "polities_x_preview.png" in capsys.readouterr().out

    def test_merge_counts(self, root: Path, capsys: pytest.CaptureFixture[str]) -> None:
        """Refined, conflicting and uncovered counts are printed when any."""
        (root / "test" / "layers" / "polity.toml").write_text(HAND, "utf-8")
        assert main(["--dataset", "test"]) == 0
        assert "0 refined from other sources, 1 conflict(s)" in capsys.readouterr().out

    def test_error(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Errors are printed and give status 1."""
        assert main([]) == 1
        assert capsys.readouterr().err.startswith("saskan-import-polities: ")
