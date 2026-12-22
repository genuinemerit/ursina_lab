"""Tests for the import report and preview (DD-012 D8)."""

from PIL import Image

from saskan_grid.domain.models import HexCoord, ImageAlignment
from saskan_grid.infrastructure.importers.land_water import WATER
from saskan_grid.infrastructure.importers.report import (
    ImportSummary,
    preview_image,
    report_markdown,
)

from .conftest import SETTINGS, half_map

A = HexCoord(0, 0, 0)
B = HexCoord(1, 0, -1)


def summary(**changes: object) -> ImportSummary:
    """Return a summary of two tiles, one land and one water."""
    fields: dict[str, object] = {
        "dataset": "test",
        "source": "source.map",
        "image": ImageAlignment("map.png", 200, 100, 1.0, (100, 50)),
        "tiles": 3,
        "surfaces": {A: "land", B: "water"},
        "conflicts": {"surface": (), "water_fraction": ()},
        "dry_run": False,
    }
    fields.update(changes)
    return ImportSummary(**fields)  # type: ignore[arg-type]


def test_report() -> None:
    """Settings, counts and no conflicts."""
    text = report_markdown(summary(), SETTINGS)
    assert text.startswith("# Land/water import: test\n")
    assert "(DD-012).\n" in text
    assert "hue 160–240°, saturation 20–255, value 30–140" in text
    assert (
        "| land | 1 |\n| water | 1 |\n| mixed | 0 |\n| off the image or ignored | 1 |"
        in text
    )
    assert "| **total** | **3** |" in text
    assert "None: no tile holds a record from another source." in text


def test_report_changes_and_boxes() -> None:
    """Changed tiles and ignore boxes are reported (DD-018 D3, D4)."""
    text = report_markdown(
        summary(
            changed=3,
            image=ImageAlignment("map.png", 200, 100, 1.0, (100, 50), ((1, 2, 3, 4),)),
        ),
        SETTINGS,
    )
    assert "- Ignored boxes (pixels): [1, 2, 3, 4]" in text
    assert "since the last import from this source: 3 tile(s)." in text
    assert "- Ignored boxes (pixels): none" in report_markdown(summary(), SETTINGS)


def test_report_dry_run_and_conflicts() -> None:
    """A dry run says so; conflicts list their tiles by layer."""
    text = report_markdown(
        summary(dry_run=True, conflicts={"surface": (A, B), "water_fraction": ()}),
        SETTINGS,
    )
    assert "as a dry run: no layer file was changed." in text
    assert "- `surface`: 2 tile(s) kept from another source: [0, 0], [1, 0]" in text
    assert "water_fraction`:" not in text


def test_preview() -> None:
    """Water is tinted blue over the faded map; scaled down, not up."""
    image = half_map()
    mask = Image.new("L", image.size, 0)
    mask.paste(WATER, (0, 0, 100, 100))
    preview = preview_image(image, mask, 100, 16)
    assert preview.size == (100, 50)
    assert preview.mode == "P"
    red, _, blue = preview.convert("RGB").getpixel((10, 25))  # type: ignore[misc]
    assert blue > red
    assert preview_image(image, mask, 400, 16).size == (200, 100)
