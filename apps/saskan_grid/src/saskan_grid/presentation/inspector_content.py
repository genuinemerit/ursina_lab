"""
What the inspector panel says about one tile on one day (DD-008 D5–D7).

All text comes from the glossary (``ui.inspector.*``, ``polity_level.*`` and
the labelling rules in ``labels``). Nothing here imports Ursina.
"""

from dataclasses import dataclass

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.grid import WorldPoint
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.polity import PolityLevel
from saskan_grid.domain.models.registry import NONE
from saskan_grid.domain.models.time import Day, Validity
from saskan_grid.domain.services.borders import LEVELS_DOWN
from saskan_grid.domain.services.layout import hex_to_world
from saskan_grid.domain.services.politics import POLITY_LAYER, polity_at, value_on_day
from saskan_grid.domain.services.timeline import record_on_day
from saskan_grid.presentation.labels import Labeler


@dataclass(frozen=True, slots=True)
class InspectorRow:
    """
    One row: a label, a value, and an optional note (source and days).

    Attributes:
        label: What the row is, e.g. "Landform".
        value: Its value, e.g. "Hills".
        note: Where the value comes from, e.g. "Test bed, always".
    """

    label: str
    value: str
    note: str = ""


@dataclass(frozen=True, slots=True)
class InspectorContent:
    """Everything the panel shows."""

    title: str
    position: str
    politics: tuple[InspectorRow, ...]
    layers: tuple[InspectorRow, ...]


@dataclass(frozen=True, slots=True)
class InspectorWriter:
    """
    Writes inspector content for tiles of one dataset.

    Attributes:
        dataset: The map.
        glossary: Display text by tag.
        layer_order: Layers to list, in order.
        origin: Positions are given in km east and south of this point.
    """

    dataset: Dataset
    glossary: Glossary
    layer_order: tuple[str, ...]
    origin: WorldPoint

    def content(self, tile: HexCoord, day: Day) -> InspectorContent:
        """Return the panel content for the tile on the day."""
        point = hex_to_world(self.dataset.spec, tile)
        text = self.glossary.text
        return InspectorContent(
            title=text("ui.inspector.title", q=tile.q, r=tile.r),
            position=text(
                "ui.inspector.position",
                east=_tidy(point.x_km - self.origin.x_km),
                south=_tidy(self.origin.y_km - point.y_km),
            ),
            politics=self._politics(tile, day),
            layers=tuple(self._layer_row(name, tile, day) for name in self.layer_order),
        )

    def _politics(self, tile: HexCoord, day: Day) -> tuple[InspectorRow, ...]:
        text = self.glossary.text
        labeler = Labeler(self.dataset, self.glossary)
        layer = self.dataset.layers.get(POLITY_LAYER)
        unclaimed = layer is not None and value_on_day(layer, tile, day) == NONE
        # A zone tile shows only its zone; other tiles show every level but
        # the zone (DD-017 D3).
        in_zone = bool(polity_at(self.dataset, tile, PolityLevel.ZONE, day))
        rows: list[InspectorRow] = []
        for level in LEVELS_DOWN:
            if (level is PolityLevel.ZONE) is not in_zone:
                continue
            ids = polity_at(self.dataset, tile, level, day)
            if ids is None:
                value = text("ui.legend.no_data")
            elif unclaimed:
                value = text("ui.legend.none")
            elif not ids:
                value = text("ui.inspector.empty")
            else:
                value = ", ".join(
                    labeler.entry_name("polities", polity_id, day) for polity_id in ids
                )
            rows.append(InspectorRow(text(_level_tag(level)), value))
        return tuple(rows)

    def _layer_row(self, name: str, tile: HexCoord, day: Day) -> InspectorRow:
        text = self.glossary.text
        layer = self.dataset.layers[name]
        label = text(f"layer.{name}.name")
        record = record_on_day(layer, tile, day)
        if record is None:
            return InspectorRow(label, text("ui.legend.no_data"))
        labeler = Labeler(self.dataset, self.glossary)
        value = labeler.value_text(layer.definition, record.value, day)
        source = self.dataset.sources.get(record.source)
        source_name = text(source.name) if source is not None else record.source
        note = text(
            "ui.inspector.source", source=source_name, days=self.days(record.validity)
        )
        return InspectorRow(label, value, note)

    def days(self, validity: Validity) -> str:
        """Return when a record holds, in words."""
        text = self.glossary.text
        start, end = validity.valid_from, validity.valid_to
        if start is None and end is None:
            return text("ui.inspector.always")
        if end is None:
            return text("ui.inspector.since", day=start)
        if start is None:
            return text("ui.inspector.until", day=end)
        return text("ui.inspector.between", start=start, end=end)


def _tidy(km: float) -> float:
    """Drop float noise, so a coordinate near zero never shows as "-0"."""
    return round(km, 6) + 0.0


def _level_tag(level: PolityLevel) -> str:
    return f"polity_level.{level}"
