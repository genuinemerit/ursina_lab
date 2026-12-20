"""
What the heads-up display says (DD-006 D8, D14).

Every label is a tag looked up in the glossary: ``layer.<name>.name`` for the
layer, ``category.<name>``, ``unit.<name>``, ``<layer>.<value>`` for enum
values, the entry's name on the day for polities and districts, and ``ui.*``
for the HUD's own words. Nothing here imports Ursina.
"""

from dataclasses import dataclass

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.registry import NONE, LayerDef, ValueKind
from saskan_grid.domain.models.time import Day
from saskan_grid.presentation.coloring import Colorer, legend_items
from saskan_grid.presentation.labels import Labeler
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

    def _subtitle(self, definition: LayerDef, day: Day, tile_opacity: float) -> str:
        text = self.glossary.text
        parts = [text(f"category.{definition.category}"), text("ui.hud.day", day=day)]
        if tile_opacity < 1.0:
            parts.append(text("ui.hud.tile_opacity", percent=round(tile_opacity * 100)))
        return SEPARATOR.join(parts)

    def content(
        self,
        colorer: Colorer,
        day: Day,
        no_data: Rgba | None,
        tile_opacity: float = 1.0,
    ) -> HudContent:
        """
        Return the HUD text for a layer on a day.

        Args:
            colorer: The layer, its values on the day, and their colours.
            day: The day shown.
            no_data: The no-data colour, or None if every tile has a value.
            tile_opacity: Tile opacity, noted in the subtitle when below 1.
        """
        definition = colorer.definition
        glossary = self.glossary
        title = glossary.text(f"layer.{definition.name}.name")
        subtitle = self._subtitle(definition, day, tile_opacity)
        items = legend_items(colorer)
        labeler = Labeler(self.dataset, glossary)
        lines = [
            HudLine(labeler.key_text(colorer.definition, item.key, day), item.color)
            for item in items
        ]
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
