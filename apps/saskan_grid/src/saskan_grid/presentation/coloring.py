"""
Tile colours and legend entries for a layer on a day (DD-006 D5, D6).

Every layer can be drawn without configuration: num layers get a gradient,
and enum values and catalog ids with no configured colour get a stable
generated colour. Nothing here imports Ursina.
"""

import colorsys
import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.registry import NONE, LayerDef, LayerValue, ValueKind
from saskan_grid.presentation.style import LayerStyle, Rgba

# Gradient used by num layers with no configured low / high.
DEFAULT_LOW: Rgba = (0.15, 0.15, 0.15, 1.0)
DEFAULT_HIGH: Rgba = (0.95, 0.95, 0.95, 1.0)

# Ranges for generated colours: hue, lightness and saturation each come from
# their own bytes of the digest, so two tags with close hues still differ.
_LIGHTNESS = (0.45, 0.72)
_SATURATION = (0.35, 0.65)


def generated_color(key: str) -> Rgba:
    """
    Return a colour derived from a tag; the same tag always gives the same one.

    The colour comes from a SHA-256 digest of the tag, not ``hash()``, which
    changes between runs.
    """
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    hue = int.from_bytes(digest[:2], "big") / 65536
    lightness = _LIGHTNESS[0] + (_LIGHTNESS[1] - _LIGHTNESS[0]) * digest[2] / 255
    saturation = _SATURATION[0] + (_SATURATION[1] - _SATURATION[0]) * digest[3] / 255
    red, green, blue = colorsys.hls_to_rgb(hue, lightness, saturation)
    return (red, green, blue, 1.0)


def mix(colors: Sequence[Rgba]) -> Rgba:
    """Return the average of one or more colours."""
    count = len(colors)
    red, green, blue, alpha = (sum(c[i] for c in colors) / count for i in range(4))
    return (red, green, blue, alpha)


def _blend(low: Rgba, high: Rgba, fraction: float) -> Rgba:
    red, green, blue, alpha = (low[i] + (high[i] - low[i]) * fraction for i in range(4))
    return (red, green, blue, alpha)


def _span(
    definition: LayerDef, values: Mapping[HexCoord, LayerValue]
) -> tuple[float, float] | None:
    """The num range to colour over: the registry range, or the values present."""
    if definition.value_range is not None:
        low, high = definition.value_range
        return (float(low), float(high))
    numbers = [float(v) for v in values.values() if isinstance(v, float)]
    if not numbers:
        return None
    return (min(numbers), max(numbers))


class Colorer:
    """Colours for one layer's values on one day."""

    def __init__(
        self,
        definition: LayerDef,
        values: Mapping[HexCoord, LayerValue],
        style: LayerStyle,
    ) -> None:
        """Prepare the colour rule for the layer and the values shown."""
        self.definition = definition
        self.values = values
        self.style = style
        self.span = (
            _span(definition, values) if definition.kind is ValueKind.NUM else None
        )

    @property
    def low(self) -> Rgba:
        """Gradient start for num layers."""
        return self.style.low or DEFAULT_LOW

    @property
    def high(self) -> Rgba:
        """Gradient end for num layers."""
        return self.style.high or DEFAULT_HIGH

    def key_color(self, key: str) -> Rgba:
        """Colour of an enum value, a catalog id or "none"."""
        configured = self.style.colors.get(key)
        if configured is not None:
            return configured
        return generated_color(f"{self.definition.name}.{key}")

    def number_color(self, number: float) -> Rgba:
        """Colour of a num value on the gradient, clamped to its ends."""
        if self.span is None or self.span[0] == self.span[1]:
            return _blend(self.low, self.high, 0.5)
        low, high = self.span
        fraction = min(1.0, max(0.0, (number - low) / (high - low)))
        return _blend(self.low, self.high, fraction)

    def value_color(self, value: LayerValue) -> Rgba | None:
        """Colour of any value; None means no data (an empty refs list)."""
        if isinstance(value, float):
            return self.number_color(value)
        if isinstance(value, tuple):
            if not value:
                return None
            return mix([self.key_color(key) for key in value])
        return self.key_color(value)


@dataclass(frozen=True, slots=True)
class LegendItem:
    """
    One legend line before labelling.

    Attributes:
        key: The num value, enum value, catalog id or "none".
        color: Its swatch colour.
    """

    key: float | str
    color: Rgba


def legend_items(colorer: Colorer) -> list[LegendItem]:
    """
    Return the legend for the layer: num low and high; every enum value in
    registry order; the ref / refs ids present, "none" first, then by id
    (the HUD re-sorts them by display name).
    """
    definition = colorer.definition
    if definition.kind is ValueKind.NUM:
        if colorer.span is None:
            return []
        low, high = colorer.span
        return [LegendItem(low, colorer.low), LegendItem(high, colorer.high)]
    if definition.kind is ValueKind.ENUM:
        return [LegendItem(v, colorer.key_color(v)) for v in definition.values]
    present: set[str] = set()
    for value in colorer.values.values():
        # Ref values are one id (str); refs values are a tuple of ids.
        present.update(value if isinstance(value, tuple) else (str(value),))
    ordered = sorted(present, key=lambda key: (key != NONE, key))
    return [LegendItem(key, colorer.key_color(key)) for key in ordered]
