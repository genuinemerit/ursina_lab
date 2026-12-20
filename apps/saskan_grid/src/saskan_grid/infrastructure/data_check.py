"""
Dataset checks for hand editing (DD-013 D6–D9): a summary of what a loaded
dataset holds, and the glossary tags it uses that have no text.

Loading itself does the real checking (schemas and meaning, DD-004); this
module only reports on a dataset that loaded.
"""

from dataclasses import dataclass

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.registry import ValueKind
from saskan_grid.domain.services.layout import hexes_in_extent


@dataclass(frozen=True, slots=True)
class LayerSummary:
    """One layer's size: its records and the tiles they cover."""

    name: str
    records: int
    tiles: int


@dataclass(frozen=True, slots=True)
class DatasetReport:
    """
    What a loaded dataset holds, and its missing glossary tags.

    Attributes:
        level: Grid level name, e.g. "L0".
        tiles: Tiles in the extent.
        layers: Layer sizes, in file-name order.
        polities: Polity catalog size.
        memberships: Membership links between polities.
        districts: District catalog size.
        sources: Source catalog size.
        missing_tags: Tags the dataset uses with no glossary text, sorted.
    """

    level: str
    tiles: int
    layers: tuple[LayerSummary, ...]
    polities: int
    memberships: int
    districts: int
    sources: int
    missing_tags: tuple[str, ...]


def used_tags(dataset: Dataset) -> frozenset[str]:
    """
    Return every glossary tag the app may show for this dataset.

    These are layer names, units of number layers, values of enum layers,
    polity names, titles and levels, district names and kinds, and source
    names.
    """
    tags: set[str] = set()
    for name, layer in dataset.layers.items():
        definition = layer.definition
        tags.add(f"layer.{name}.name")
        if definition.kind is ValueKind.NUM:
            tags.add(f"unit.{definition.unit}")
        if definition.kind is ValueKind.ENUM:
            tags.update(f"{name}.{value}" for value in definition.values)
    for polity in dataset.polities.polities.values():
        tags.update(record.name for record in polity.names)
        tags.add(f"polity_level.{polity.level}")
        if polity.title is not None:
            tags.add(polity.title)
    for district in dataset.districts.values():
        tags.update(record.name for record in district.names)
        tags.add(district.kind)
    tags.update(source.name for source in dataset.sources.values())
    return frozenset(tags)


def dataset_report(dataset: Dataset, glossary: Glossary) -> DatasetReport:
    """Summarise a loaded dataset and list its missing glossary tags."""
    layers = tuple(
        LayerSummary(
            name,
            len(layer.records),
            len({tile for record in layer.records for tile in record.tiles}),
        )
        for name, layer in sorted(dataset.layers.items())
    )
    missing = sorted(tag for tag in used_tags(dataset) if tag not in glossary.texts)
    return DatasetReport(
        level=dataset.spec.level,
        tiles=len(hexes_in_extent(dataset.spec, dataset.extent)),
        layers=layers,
        polities=len(dataset.polities.polities),
        memberships=len(dataset.polities.memberships),
        districts=len(dataset.districts),
        sources=len(dataset.sources),
        missing_tags=tuple(missing),
    )


def report_text(name: str, report: DatasetReport) -> str:
    """
    Return the report as plain text, e.g.::

        testbed: OK
          level L0, 144 tiles
          layers:
            claims    2 records, 4 tiles
          polities 9 (8 memberships), districts 2, sources 2
    """
    lines = [f"{name}: OK", f"  level {report.level}, {report.tiles} tiles"]
    if report.layers:
        width = max(len(layer.name) for layer in report.layers)
        lines.append("  layers:")
        lines.extend(
            f"    {layer.name:<{width}}  {_count(layer.records, 'record'):>12}, "
            f"{_count(layer.tiles, 'tile')}"
            for layer in report.layers
        )
    else:
        lines.append("  layers: none")
    lines.append(
        f"  polities {report.polities} ({report.memberships} memberships), "
        f"districts {report.districts}, sources {report.sources}"
    )
    if report.missing_tags:
        lines.append(
            f"  warnings: {_count(len(report.missing_tags), 'missing glossary tag')}"
        )
        lines.extend(f"    {tag}" for tag in report.missing_tags)
    return "\n".join(lines)


def _count(number: int, noun: str) -> str:
    """Return e.g. "1 record" or "3 records"."""
    return f"{number} {noun}" if number == 1 else f"{number} {noun}s"


def error_text(name: str, error: Exception) -> str:
    """Return a failed dataset's report as plain text."""
    return f"{name}: ERROR\n  {error}"
