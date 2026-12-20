"""
Display settings: colours, keys and the starting view (DD-006).

These are plain values, built by ``infrastructure/config/display_config.py``
from ``display.toml``. Nothing here imports Ursina.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from saskan_grid.domain.models.grid import WorldPoint

# Red, green, blue, alpha, each from 0 to 1.
Rgba = tuple[float, float, float, float]


def parse_color(text: str) -> Rgba:
    """
    Return a colour written as ``#rrggbb`` or ``#rrggbbaa``.

    Raises:
        ValueError: If the text is not in that form.

    Example:
        >>> parse_color("#ff000080")
        (1.0, 0.0, 0.0, 0.5019607843137255)
    """
    digits = text[1:] if text.startswith("#") else ""
    if len(digits) not in (6, 8):
        raise ValueError(f"colour must be '#rrggbb' or '#rrggbbaa', got {text!r}")
    try:
        channels = [int(digits[i : i + 2], 16) / 255 for i in range(0, len(digits), 2)]
    except ValueError as exc:
        raise ValueError(f"colour {text!r} has a non-hex digit") from exc
    if len(channels) == 3:
        channels.append(1.0)
    return (channels[0], channels[1], channels[2], channels[3])


@dataclass(frozen=True, slots=True)
class LayerStyle:
    """
    Optional colours for one layer.

    Attributes:
        colors: By enum value, by catalog id, or by ``"none"``.
        low: Gradient start for num layers.
        high: Gradient end for num layers.
    """

    colors: Mapping[str, Rgba] = field(default_factory=dict)
    low: Rgba | None = None
    high: Rgba | None = None

    def __post_init__(self) -> None:
        """Freeze the mapping."""
        object.__setattr__(self, "colors", MappingProxyType(dict(self.colors)))


@dataclass(frozen=True, slots=True)
class ViewSettings:
    """
    The starting view.

    Attributes:
        layer: Layer shown at start.
        day: Day shown at start.
        day_step: Days per key press.
        legend_max: Most ref / refs entries in the legend.
        fit_margin: Space around the extent when the camera fits it (1 = none).
        show_fps: Whether the frame-rate counter is shown (``[window]``).
    """

    layer: str
    day: int
    day_step: int
    legend_max: int
    fit_margin: float
    show_fps: bool = True


@dataclass(frozen=True, slots=True)
class KeySettings:
    """Ursina key names for each action, e.g. ``"tab"``, ``"shift+tab"``."""

    next_layer: str
    previous_layer: str
    day_forward: str
    day_back: str
    toggle_borders: str
    quit: str
    clear_selection: str


@dataclass(frozen=True, slots=True)
class Palette:
    """Colours that do not depend on a layer."""

    background: Rgba
    outline: Rgba
    no_data: Rgba
    outline_thickness: float


@dataclass(frozen=True, slots=True)
class LineStyle:
    """
    How one kind of line is drawn.

    Attributes:
        color: Line colour.
        thickness: Width in pixels.
        dash: (dash_km, gap_km) for a dashed line, or None for solid.
    """

    color: Rgba
    thickness: float
    dash: tuple[float, float] | None = None


@dataclass(frozen=True, slots=True)
class BorderSettings:
    """
    Border lines by level (DD-007).

    Attributes:
        land: Land (frontier) borders.
        region: Region borders.
        province: Province borders.
        loose_alpha: Opacity factor for borders of loose polities.
    """

    land: LineStyle
    region: LineStyle
    province: LineStyle
    loose_alpha: float


@dataclass(frozen=True, slots=True)
class ClaimStyle:
    """Hatching over claimed tiles: line style and spacing in km."""

    line: LineStyle
    spacing_km: float


@dataclass(frozen=True, slots=True)
class SelectionStyle:
    """
    How the hovered and selected tiles are marked (DD-008 D3).

    Attributes:
        outline: The selected tile's outline.
        fill: A light fill over the selected tile.
        hover: The outline of the tile under the mouse.
    """

    outline: LineStyle
    fill: Rgba
    hover: LineStyle


@dataclass(frozen=True, slots=True)
class InspectorSettings:
    """
    The inspector panel.

    Attributes:
        width: Panel width in Ursina UI units (the window is 1 high).
        text_scale: Text scale.
        origin: World point that positions are given from, east and south;
            the north-west corner of the reference map, so they read positive.
    """

    width: float
    text_scale: float
    origin: WorldPoint


@dataclass(frozen=True, slots=True)
class DisplaySettings:
    """Everything ``display.toml`` configures."""

    view: ViewSettings
    keys: KeySettings
    palette: Palette
    borders: BorderSettings
    claims: ClaimStyle
    selection: SelectionStyle
    inspector: InspectorSettings
    styles: Mapping[str, LayerStyle] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Freeze the mapping."""
        object.__setattr__(self, "styles", MappingProxyType(dict(self.styles)))

    def style(self, layer: str) -> LayerStyle:
        """Return the layer's style, or an empty one."""
        return self.styles.get(layer, LayerStyle())
