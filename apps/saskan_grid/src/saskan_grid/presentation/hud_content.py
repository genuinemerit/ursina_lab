"""
What the heads-up display says (DD-006 D8, D14).

Every label is a tag looked up in the glossary: ``layer.<name>.name`` for the
layer, ``category.<name>``, ``unit.<name>``, ``<layer>.<value>`` for enum
values, the entry's name on the day for polities and districts, and ``ui.*``
for the HUD's own words. Nothing here imports Ursina.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.district import District
from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.polity import Polity
from saskan_grid.domain.models.registry import NONE, ValueKind
from saskan_grid.domain.models.time import Day
from saskan_grid.domain.services.politics import name_on_day
from saskan_grid.presentation.coloring import Colorer, LegendItem, legend_items
from saskan_grid.presentation.style import Rgba

SEPARATOR = "  ·  "


@dataclass(frozen=True, slots=True)
class HudLine:
    """One legend line: text, and a swatch colour if it has one."""

    text: str
    color: Rgba | None = None


@dataclass(frozen=True, slots=True)
class HudContent:
    """The HUD's title, subtitle and legend lines."""

    title: str
    subtitle: str
    legend: tuple[HudLine, ...]


def _catalog(dataset: Dataset, name: str | None) -> Mapping[str, Polity | District]:
    if name == "polities":
        return dataset.polities.polities
    if name == "districts":
        return dataset.districts
    return {}


@dataclass(frozen=True, slots=True)
class HudWriter:
    """
    Writes HUD text for any layer of one dataset.

    Attributes:
        dataset: Where catalog entries are found.
        glossary: Display text by tag.
        legend_max: Most ref / refs entries before "+N more".
    """

    dataset: Dataset
    glossary: Glossary
    legend_max: int

    def content(self, colorer: Colorer, day: Day, no_data: Rgba | None) -> HudContent:
        """
        Return the HUD text for a layer on a day.

        Args:
            colorer: The layer, its values on the day, and their colours.
            day: The day shown.
            no_data: The no-data colour, or None if every tile has a value.
        """
        definition = colorer.definition
        glossary = self.glossary
        title = glossary.text(f"layer.{definition.name}.name")
        subtitle = SEPARATOR.join(
            (
                glossary.text(f"category.{definition.category}"),
                glossary.text("ui.hud.day", day=day),
            )
        )
        items = legend_items(colorer)
        lines = [HudLine(self._label(colorer, item, day), item.color) for item in items]
        is_ref = definition.kind in (ValueKind.REF, ValueKind.REFS)
        if is_ref:
            # "none" first, then by display name.
            order = sorted(
                range(len(items)),
                key=lambda i: (items[i].key != NONE, lines[i].text.casefold()),
            )
            lines = [lines[i] for i in order]
        if is_ref and len(lines) > self.legend_max:
            hidden = len(lines) - self.legend_max
            lines = lines[: self.legend_max]
            lines.append(HudLine(glossary.text("ui.legend.more", count=hidden)))
        if no_data is not None:
            lines.append(HudLine(glossary.text("ui.legend.no_data"), no_data))
        return HudContent(title, subtitle, tuple(lines))

    def _label(self, colorer: Colorer, item: LegendItem, day: Day) -> str:
        definition = colorer.definition
        glossary = self.glossary
        if isinstance(item.key, float):
            return f"{item.key:g} {glossary.text(f'unit.{definition.unit}')}"
        if definition.kind is ValueKind.ENUM:
            return glossary.text(f"{definition.name}.{item.key}")
        if item.key == NONE:
            return glossary.text("ui.legend.none")
        entry = _catalog(self.dataset, definition.catalog).get(item.key)
        name = None if entry is None else name_on_day(entry, day)
        return glossary.text(name or item.key)
