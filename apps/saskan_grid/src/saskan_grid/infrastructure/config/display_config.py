"""
Load display settings from TOML configuration (``display.toml``, DD-006).

The packaged ``display.toml`` (next to this module) is used unless another
file is given. Layer styles are checked against the registry. The starting
layer is the configured one if the dataset has it, or else the dataset's
first layer in registry order (DD-011 D3).
"""

from collections.abc import Collection
from dataclasses import replace
from pathlib import Path
from typing import Any

from saskan_grid.domain.models.grid import WorldPoint
from saskan_grid.domain.models.registry import NONE, LayerDef, Registry, ValueKind
from saskan_grid.domain.models.tag import tag
from saskan_grid.infrastructure.config.toml_config import (
    number,
    read_config,
    required_table,
    text,
    whole,
)
from saskan_grid.presentation.style import (
    Action,
    BorderSettings,
    CameraSettings,
    ClaimStyle,
    DisplaySettings,
    InspectorSettings,
    KeySettings,
    CollectSettings,
    LayerStyle,
    LevelSettings,
    MeasureSettings,
    LineStyle,
    Palette,
    Rgba,
    SelectionStyle,
    ViewSettings,
    parse_color,
)

DEFAULT_CONFIG_NAME = "display.toml"


def load_display_settings(
    registry: Registry, dataset_layers: Collection[str], path: Path | None = None
) -> DisplaySettings:
    """
    Load display settings.

    Args:
        registry: Layer definitions that styles are checked against.
        dataset_layers: Names of the layers the dataset has.
        path: Config file to read; defaults to the packaged display.toml.

    Raises:
        ValueError: If the file cannot be read or parsed, or a setting is
            missing or invalid. The message names the file and the field.
    """
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    view = _view(required_table(data, "view", source), registry, dataset_layers, source)
    window = data.get("window", {})
    if not isinstance(window, dict):
        raise ValueError(f"{source}: [window] must be a table")
    view = replace(
        view,
        show_fps=_flag(window, "show_fps", "window", source),
        show_help=_flag(
            required_table(data, "view", source), "show_help", "view", source
        ),
        tile_opacity_steps=_opacity_steps(
            required_table(data, "underlay", source), source
        ),
    )
    keys = required_table(data, "keys", source)
    colors = required_table(data, "colors", source)
    borders = required_table(data, "borders", source)
    claims = required_table(data, "claims", source)
    camera = required_table(data, "camera", source)
    selection = required_table(data, "selection", source)
    inspector = required_table(data, "inspector", source)
    layers = data.get("layers", {})
    if not isinstance(layers, dict):
        raise ValueError(f"{source}: [layers] must be a table")
    return DisplaySettings(
        view=view,
        keys=_keys(keys, source),
        palette=Palette(
            background=_color(colors, "background", "colors", source),
            outline=_color(colors, "outline", "colors", source),
            no_data=_color(colors, "no_data", "colors", source),
            outline_thickness=_positive(colors, "outline_thickness", "colors", source),
        ),
        borders=_borders(
            borders,
            ClaimStyle(
                line=_line(claims, "claims", source),
                spacing_km=_positive(claims, "spacing_km", "claims", source),
            ),
            source,
        ),
        selection=SelectionStyle(
            outline=_line(selection, "selection", source),
            fill=_color(selection, "fill", "selection", source),
            hover=_line(
                required_table(selection, "hover", source, "selection."),
                "selection.hover",
                source,
            ),
        ),
        inspector=InspectorSettings(
            width=_positive(inspector, "width", "inspector", source),
            text_scale=_positive(inspector, "text_scale", "inspector", source),
            origin=WorldPoint(
                number(inspector, "origin_x_km", "inspector", source),
                number(inspector, "origin_y_km", "inspector", source),
            ),
        ),
        camera=_camera(camera, source),
        levels=_levels(required_table(data, "levels", source), source),
        measure=_measure(required_table(data, "measure", source), source),
        collect=_collect(required_table(data, "collect", source), source),
        styles={
            name: _style(name, table, registry, source)
            for name, table in layers.items()
        },
    )


def _positive(table: dict[str, Any], name: str, table_name: str, source: str) -> float:
    value = number(table, name, table_name, source)
    if value <= 0:
        raise ValueError(f"{source}: [{table_name}] {name} must be positive")
    return value


def _line(table: dict[str, Any], where: str, source: str) -> LineStyle:
    """Read color, thickness and an optional dash_km / gap_km pair."""
    has_dash, has_gap = "dash_km" in table, "gap_km" in table
    if has_dash != has_gap:
        raise ValueError(f"{source}: [{where}] needs dash_km and gap_km together")
    dash = None
    if has_dash:
        dash = (
            _positive(table, "dash_km", where, source),
            _positive(table, "gap_km", where, source),
        )
    return LineStyle(
        color=_color(table, "color", where, source),
        thickness=_positive(table, "thickness", where, source),
        dash=dash,
    )


def _borders(table: dict[str, Any], claims: ClaimStyle, source: str) -> BorderSettings:
    lines = {
        level: _line(
            required_table(table, level, source, "borders."), f"borders.{level}", source
        )
        for level in ("land", "region", "province")
    }
    loose_alpha = number(table, "loose_alpha", "borders", source)
    if not 0 < loose_alpha <= 1:
        raise ValueError(f"{source}: [borders] loose_alpha must be in (0, 1]")
    return BorderSettings(
        land=lines["land"],
        region=lines["region"],
        province=lines["province"],
        loose_alpha=loose_alpha,
        claims=claims,
    )


def _keys(table: dict[str, Any], source: str) -> KeySettings:
    bindings = {action: text(table, action, "keys", source) for action in Action}
    try:
        return KeySettings(bindings)
    except ValueError as exc:
        raise ValueError(f"{source}: [keys] {exc}") from exc


def _camera(table: dict[str, Any], source: str) -> CameraSettings:
    def positive(name: str) -> float:
        return _positive(table, name, "camera", source)

    settings = CameraSettings(
        zoom_step=positive("zoom_step"),
        zoom_speed=positive("zoom_speed"),
        min_distance_km=positive("min_distance_km"),
        max_distance=positive("max_distance"),
        max_tilt_deg=positive("max_tilt_deg"),
        pan_speed=positive("pan_speed"),
        rotate_speed_deg=positive("rotate_speed_deg"),
        drag_rotate_deg=positive("drag_rotate_deg"),
    )
    if settings.zoom_step <= 1:
        raise ValueError(f"{source}: [camera] zoom_step must be greater than 1")
    if settings.max_distance < 1:
        raise ValueError(f"{source}: [camera] max_distance must be at least 1")
    if settings.max_tilt_deg >= 90:
        raise ValueError(f"{source}: [camera] max_tilt_deg must be below 90")
    return settings


def _collect(table: dict[str, Any], source: str) -> CollectSettings:
    return CollectSettings(
        fill=_color(table, "fill", "collect", source),
        outline=_line(
            required_table(table, "outline", source, "collect."),
            "collect.outline",
            source,
        ),
    )


def _measure(table: dict[str, Any], source: str) -> MeasureSettings:
    def sub(name: str) -> LineStyle:
        where = f"measure.{name}"
        return _line(required_table(table, name, source, "measure."), where, source)

    return MeasureSettings(
        drag_threshold_px=_positive(table, "drag_threshold_px", "measure", source),
        line=sub("line"),
        edge=sub("edge"),
        dot_size=_positive(table, "dot_size", "measure", source),
        text_scale=_positive(table, "text_scale", "measure", source),
    )


def _levels(table: dict[str, Any], source: str) -> LevelSettings:
    opacity = number(table, "context_opacity", "levels", source)
    if not 0 <= opacity <= 1:
        raise ValueError(f"{source}: [levels] context_opacity must be from 0 to 1")
    return LevelSettings(
        context_opacity=opacity,
        parent_outline=_line(
            required_table(table, "parent_outline", source, "levels."),
            "levels.parent_outline",
            source,
        ),
        view_widths=_positive(table, "view_widths", "levels", source),
        min_distance_km=_positive(table, "min_distance_km", "levels", source),
    )


def _opacity_steps(table: dict[str, Any], source: str) -> tuple[float, ...]:
    steps = table.get("tile_opacity_steps")
    if (
        not isinstance(steps, list)
        or not steps
        or not all(
            isinstance(step, (int, float))
            and not isinstance(step, bool)
            and 0 <= step <= 1
            for step in steps
        )
    ):
        raise ValueError(
            f"{source}: [underlay] tile_opacity_steps must be a list of "
            "numbers from 0 to 1"
        )
    return tuple(float(step) for step in steps)


def _flag(table: dict[str, Any], name: str, table_name: str, source: str) -> bool:
    """Read an optional true / false setting; it defaults to true."""
    value = table.get(name, True)
    if not isinstance(value, bool):
        raise ValueError(f"{source}: [{table_name}] {name} must be true or false")
    return value


def _view(
    table: dict[str, Any],
    registry: Registry,
    dataset_layers: Collection[str],
    source: str,
) -> ViewSettings:
    layer = _start_layer(text(table, "layer", "view", source), registry, dataset_layers)
    if layer is None:
        raise ValueError(f"{source}: the dataset has no layers to show")
    day_step = whole(table, "day_step", "view", source)
    legend_max = whole(table, "legend_max", "view", source)
    for name, value in (("day_step", day_step), ("legend_max", legend_max)):
        if value <= 0:
            raise ValueError(f"{source}: [view] {name} must be positive")
    fit_margin = number(table, "fit_margin", "view", source)
    if fit_margin < 1:
        raise ValueError(f"{source}: [view] fit_margin must be at least 1")
    return ViewSettings(
        layer=layer,
        day=whole(table, "day", "view", source),
        day_step=day_step,
        legend_max=legend_max,
        fit_margin=fit_margin,
    )


def _start_layer(
    layer: str, registry: Registry, dataset_layers: Collection[str]
) -> str | None:
    """The configured layer, or else the dataset's first in registry order (D3)."""
    if layer in dataset_layers:
        return layer
    return next((name for name in registry.layers if name in dataset_layers), None)


def _color(table: dict[str, Any], name: str, table_name: str, source: str) -> Rgba:
    value = text(table, name, table_name, source)
    try:
        return parse_color(value)
    except ValueError as exc:
        raise ValueError(f"{source}: [{table_name}] {name}: {exc}") from exc


def _style(name: str, table: object, registry: Registry, source: str) -> LayerStyle:
    where = f"layers.{name}"
    if name not in registry.layers:
        raise ValueError(f"{source}: [{where}]: layer {name!r} is not in the registry")
    if not isinstance(table, dict):
        raise ValueError(f"{source}: [{where}] must be a table")
    definition = registry.layers[name]
    if definition.kind is ValueKind.NUM:
        if set(table) != {"low", "high"}:
            raise ValueError(
                f"{source}: [{where}]: a num layer style has exactly low and high"
            )
        return LayerStyle(
            low=_color(table, "low", where, source),
            high=_color(table, "high", where, source),
        )
    for key in table:
        _check_key(definition, key, f"{source}: [{where}]")
    return LayerStyle(colors={key: _color(table, key, where, source) for key in table})


def _check_key(definition: LayerDef, key: str, where: str) -> None:
    """Check that a style key is a value or id the layer can hold."""
    if definition.kind is ValueKind.ENUM:
        if key not in definition.values:
            raise ValueError(
                f"{where}: {key!r} is not a value of layer {definition.name}"
            )
        return
    if key == NONE and definition.kind is ValueKind.REF:
        return
    try:
        tag(key)
    except ValueError as exc:
        raise ValueError(
            f"{where}: {key!r} is not a {definition.catalog} id "
            "(quote ids that contain dots)"
        ) from exc
