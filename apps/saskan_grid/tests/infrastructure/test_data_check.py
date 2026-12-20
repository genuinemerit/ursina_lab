"""Tests for the dataset report (DD-013 D6–D9)."""

from dataclasses import replace

import pytest

from saskan_grid.domain.models import Glossary
from saskan_grid.infrastructure.data_check import (
    dataset_report,
    error_text,
    report_text,
    used_tags,
)
from saskan_grid.infrastructure.map_data import ConfiguredMap, load_configured_map


@pytest.fixture(name="testbed", scope="module")
def fixture_testbed() -> ConfiguredMap:
    """The test bed, its registry and the English glossary."""
    return load_configured_map(dataset="testbed")


def test_summary(testbed: ConfiguredMap) -> None:
    """Counts match the test bed's files."""
    report = dataset_report(testbed.dataset, testbed.glossary)
    assert report.level == "L0"
    assert report.tiles == 144
    assert [layer.name for layer in report.layers] == sorted(testbed.dataset.layers)
    surface = next(layer for layer in report.layers if layer.name == "surface")
    assert (surface.records, surface.tiles) == (3, 144)
    assert report.polities == len(testbed.dataset.polities.polities)
    assert report.memberships == len(testbed.dataset.polities.memberships)
    assert (report.districts, report.sources) == (2, 2)
    assert not report.missing_tags


def test_used_tags(testbed: ConfiguredMap) -> None:
    """Tags come from layers, units, enum values and every catalog."""
    tags = used_tags(testbed.dataset)
    for expected in (
        "layer.landform.name",
        "unit.m",
        "landform.desert",
        "land.saskantinon.name",
        "polity_level.province",
        "polity_title.dominion",
        "district.test_hinterland.name",
        "district_kind.hinterland",
        "source.testbed.name",
    ):
        assert expected in tags
    assert "unit.fraction" in tags  # water_fraction
    assert "layer.polity.name" in tags


def test_missing_tags(testbed: ConfiguredMap) -> None:
    """Tags without glossary text are listed once, sorted, as warnings."""
    texts = dict(testbed.glossary.texts)
    del texts["landform.desert"]
    del texts["source.testbed.name"]
    report = dataset_report(testbed.dataset, Glossary(texts))
    assert report.missing_tags == ("landform.desert", "source.testbed.name")
    text = report_text("testbed", report)
    assert "warnings: 2 missing glossary tags\n    landform.desert" in text


def test_report_text(testbed: ConfiguredMap) -> None:
    """The text names the dataset, level, layers and catalogs."""
    text = report_text("testbed", dataset_report(testbed.dataset, testbed.glossary))
    lines = text.splitlines()
    assert lines[:3] == ["testbed: OK", "  level L0, 144 tiles", "  layers:"]
    assert any(
        line.split() == ["claims", "1", "record,", "9", "tiles"] for line in lines
    )
    assert "warnings" not in text
    assert lines[-1].startswith("  polities 12 (10 memberships), districts 2")


def test_report_no_layers(testbed: ConfiguredMap) -> None:
    """A dataset without layers says so."""
    empty = replace(testbed.dataset, layers={})
    text = report_text("empty", dataset_report(empty, testbed.glossary))
    assert "  layers: none" in text.splitlines()


def test_error_text() -> None:
    """A failed dataset shows its name and the error."""
    assert error_text("x", ValueError("bad")) == "x: ERROR\n  bad"
