"""
Display text for layer values (DD-006 D14, DD-008 D6).

Shared by the HUD legend and the inspector panel. Every label is a glossary
lookup: ``unit.<name>`` after numbers, ``<layer>.<value>`` for enum values,
the entry's name on the day for catalog ids, and ``ui.legend.none`` for
``"none"``. Missing glossary text falls back to the tag. Nothing here imports
Ursina.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.district import District
from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.polity import Polity
from saskan_grid.domain.models.registry import NONE, LayerDef, LayerValue, ValueKind
from saskan_grid.domain.models.time import Day
from saskan_grid.domain.services.politics import name_on_day


def _catalog(dataset: Dataset, name: str | None) -> Mapping[str, Polity | District]:
    if name == "polities":
        return dataset.polities.polities
    if name == "districts":
        return dataset.districts
    return {}


@dataclass(frozen=True, slots=True)
class Labeler:
    """
    Turns layer values into display text for one dataset and glossary.

    Attributes:
        dataset: Where catalog entries are found.
        glossary: Display text by tag.
    """

    dataset: Dataset
    glossary: Glossary

    def entry_name(self, catalog: str | None, entry_id: str, day: Day) -> str:
        """Return a catalog entry's name on the day, or its id if unknown."""
        if entry_id == NONE:
            return self.glossary.text("ui.legend.none")
        entry = _catalog(self.dataset, catalog).get(entry_id)
        name = None if entry is None else name_on_day(entry, day)
        return self.glossary.text(name or entry_id)

    def key_text(self, definition: LayerDef, key: float | str, day: Day) -> str:
        """Return the text for one number, enum value or catalog id."""
        if isinstance(key, float):
            return f"{key:g} {self.glossary.text(f'unit.{definition.unit}')}"
        if definition.kind is ValueKind.ENUM:
            return self.glossary.text(f"{definition.name}.{key}")
        return self.entry_name(definition.catalog, key, day)

    def value_text(self, definition: LayerDef, value: LayerValue, day: Day) -> str:
        """Return the text for a whole value; a refs list is joined by commas."""
        if isinstance(value, tuple):
            if not value:
                return self.glossary.text("ui.inspector.empty")
            return ", ".join(self.key_text(definition, key, day) for key in value)
        return self.key_text(definition, value, day)
