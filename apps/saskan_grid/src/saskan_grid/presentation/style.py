"""
Display settings: colours, keys, camera and the starting view (DD-006).

These are plain values, built by ``infrastructure/config/display_config.py``
from ``display.toml``. Nothing here imports Ursina.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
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
        show_help: Whether the help panel starts shown (DD-009 D11).
        tile_opacity_steps: Tile opacities the cycle key steps through, from
            ``[underlay]`` (DD-010 D6); the first is used at start.
    """

    layer: str
    day: int
    day_step: int
    legend_max: int
    fit_margin: float
    show_fps: bool = True
    show_help: bool = True
    tile_opacity_steps: tuple[float, ...] = (1.0,)


class Action(StrEnum):
    """
    Everything a key can do; each value is its name under ``[keys]``.

    The order is the help panel's order (DD-009 D11).
    """

    NEXT_LAYER = "next_layer"
    PREVIOUS_LAYER = "previous_layer"
    DAY_FORWARD = "day_forward"
    DAY_BACK = "day_back"
    PAN_UP = "pan_up"
    PAN_DOWN = "pan_down"
    PAN_LEFT = "pan_left"
    PAN_RIGHT = "pan_right"
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    ROTATE_LEFT = "rotate_left"
    ROTATE_RIGHT = "rotate_right"
    TILT_UP = "tilt_up"
    TILT_DOWN = "tilt_down"
    RESET_VIEW = "reset_view"
    DESCEND = "descend"
    ASCEND = "ascend"
    COPY_COLLECTED = "copy_collected"
    CLEAR_COLLECTED = "clear_collected"
    CYCLE_TILE_OPACITY = "cycle_tile_opacity"
    TOGGLE_BORDERS = "toggle_borders"
    CLEAR_SELECTION = "clear_selection"
    TOGGLE_HELP = "toggle_help"
    QUIT = "quit"


@dataclass(frozen=True, slots=True)
class KeySettings:
    """
    Ursina key names by action, e.g. ``"tab"``, ``"shift+tab"``, ``"up arrow"``.

    Raises:
        ValueError: If an action has no key, or two actions share one.
    """

    bindings: Mapping[Action, str]

    def __post_init__(self) -> None:
        """Check every action is bound once; freeze the mapping."""
        missing = [action for action in Action if action not in self.bindings]
        if missing:
            raise ValueError(f"no key for {', '.join(missing)}")
        by_key: dict[str, Action] = {}
        for action in Action:
            key = self.bindings[action]
            if key in by_key:
                raise ValueError(f"{by_key[key]} and {action} share the key {key!r}")
            by_key[key] = action
        object.__setattr__(self, "bindings", MappingProxyType(dict(self.bindings)))

    def __getitem__(self, action: Action) -> str:
        """Return the key bound to the action."""
        return self.bindings[action]

    def action(self, key: str) -> Action | None:
        """Return the action bound to the key, if any."""
        for action, bound in self.bindings.items():
            if bound == key:
                return action
        return None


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
class ClaimStyle:
    """Hatching over claimed tiles: line style and spacing in km."""

    line: LineStyle
    spacing_km: float


@dataclass(frozen=True, slots=True)
class BorderSettings:
    """
    The border overlay: lines by level and claim hatching (DD-007).

    Attributes:
        land: Land (frontier) borders.
        region: Region borders.
        province: Province borders.
        zone: Lines between zones, and between a zone and unclaimed land.
        loose_alpha: Opacity factor for borders of loose polities.
        claims: Hatching over claimed tiles, toggled with the borders.
    """

    land: LineStyle
    region: LineStyle
    province: LineStyle
    zone: LineStyle
    loose_alpha: float
    claims: ClaimStyle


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
class CameraSettings:
    """
    Camera movement (DD-009 D10).

    Attributes:
        zoom_step: Distance factor per wheel notch (> 1).
        zoom_speed: Wheel notches per second while a zoom key is held.
        min_distance_km: Closest the camera comes to the point looked at.
        max_distance: Farthest, as a multiple of the fitted distance.
        max_tilt_deg: Most tilt away from straight down, below 90.
        pan_speed: Key panning, in camera distances per second.
        rotate_speed_deg: Key rotating and tilting, in degrees per second.
        drag_rotate_deg: Middle-drag rotating and tilting, in degrees per
            window height of mouse movement.
    """

    zoom_step: float
    zoom_speed: float
    min_distance_km: float
    max_distance: float
    max_tilt_deg: float
    pan_speed: float
    rotate_speed_deg: float
    drag_rotate_deg: float


@dataclass(frozen=True, slots=True)
class LevelSettings:
    """
    Moving between grid levels (DD-014 D6, D7).

    Attributes:
        context_opacity: Opacity of the coarser tiles drawn around a patch,
            from 0 (hidden) to 1, multiplied with the tile opacity.
        parent_outline: The outline of the tile a patch was entered from.
        view_widths: How many parent tiles across fill the view on descending.
        min_distance_km: Closest the camera comes while in a patch.
    """

    context_opacity: float
    parent_outline: LineStyle
    view_widths: float
    min_distance_km: float


@dataclass(frozen=True, slots=True)
class MeasureSettings:
    """
    Measuring with a left drag (DD-015 D1, D4).

    Attributes:
        drag_threshold_px: How far the mouse moves, held down, before a
            click becomes a measurement.
        line: The line's colour and width; it is drawn over a darker edge.
        edge: The edge under the line, so it shows on light and dark ground.
        dot_size: End dots, in Ursina UI units (the window is 1 high).
        text_scale: Label text scale.
    """

    drag_threshold_px: float
    line: LineStyle
    edge: LineStyle
    dot_size: float
    text_scale: float


@dataclass(frozen=True, slots=True)
class CollectSettings:
    """
    How collected tiles are marked (DD-015 D11).

    Attributes:
        fill: A light fill over each collected tile.
        outline: Their outline.
    """

    fill: Rgba
    outline: LineStyle


@dataclass(frozen=True, slots=True)
class DisplaySettings:  # pylint: disable=too-many-instance-attributes
    """Everything ``display.toml`` configures: one field per section."""

    view: ViewSettings
    keys: KeySettings
    palette: Palette
    borders: BorderSettings
    selection: SelectionStyle
    inspector: InspectorSettings
    camera: CameraSettings
    levels: LevelSettings
    measure: MeasureSettings
    collect: CollectSettings
    styles: Mapping[str, LayerStyle] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Freeze the mapping."""
        object.__setattr__(self, "styles", MappingProxyType(dict(self.styles)))

    def style(self, layer: str) -> LayerStyle:
        """Return the layer's style, or an empty one."""
        return self.styles.get(layer, LayerStyle())
