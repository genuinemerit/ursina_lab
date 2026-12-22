"""
Load display settings from TOML configuration (``display.toml``, DD-006).

The packaged ``display.toml`` (next to this module) is used unless another
file is given. ``display.schema.json`` checks every table, key, type and
range (DD-016); this module adds the checks that need the registry or the
dataset: layer styles must fit their layers, and the starting layer is the
configured one if the dataset has it, or else the dataset's first layer in
registry order (DD-011 D3).
"""

from collections.abc import Collection
from pathlib import Path
from typing import Any

from saskan_grid.domain.models.grid import WorldPoint
from saskan_grid.domain.models.registry import NONE, LayerDef, Registry, ValueKind
from saskan_grid.domain.models.tag import tag
from saskan_grid.infrastructure.config.toml_config import read_config
from saskan_grid.presentation.style import (
    Action,
    BorderSettings,
    CameraSettings,
    ClaimStyle,
    CollectSettings,
    DisplaySettings,
    InspectorSettings,
    KeySettings,
    LayerStyle,
    LevelSettings,
    LineStyle,
    MeasureSettings,
    Palette,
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
        ValueError: If the file cannot be read or parsed, does not match
            ``display.schema.json``, or a setting does not fit the registry or
            dataset. The message names the file and the field.
    """
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    colors, claims, inspector = data["colors"], data["claims"], data["inspector"]
    try:
        keys = KeySettings({action: data["keys"][action] for action in Action})
    except ValueError as exc:
        raise ValueError(f"{source}: [keys] {exc}") from exc
    return DisplaySettings(
        view=_view(data, registry, dataset_layers, source),
        keys=keys,
        palette=Palette(
            background=parse_color(colors["background"]),
            outline=parse_color(colors["outline"]),
            no_data=parse_color(colors["no_data"]),
            outline_thickness=float(colors["outline_thickness"]),
        ),
        borders=BorderSettings(
            land=_line(data["borders"]["land"]),
            region=_line(data["borders"]["region"]),
            province=_line(data["borders"]["province"]),
            zone=_line(data["borders"]["zone"]),
            loose_alpha=float(data["borders"]["loose_alpha"]),
            claims=ClaimStyle(_line(claims), float(claims["spacing_km"])),
        ),
        selection=SelectionStyle(
            outline=_line(data["selection"]),
            fill=parse_color(data["selection"]["fill"]),
            hover=_line(data["selection"]["hover"]),
        ),
        inspector=InspectorSettings(
            width=float(inspector["width"]),
            text_scale=float(inspector["text_scale"]),
            origin=WorldPoint(
                float(inspector["origin_x_km"]), float(inspector["origin_y_km"])
            ),
        ),
        camera=CameraSettings(**_floats(data["camera"])),
        levels=LevelSettings(
            context_opacity=float(data["levels"]["context_opacity"]),
            parent_outline=_line(data["levels"]["parent_outline"]),
            view_widths=float(data["levels"]["view_widths"]),
            min_distance_km=float(data["levels"]["min_distance_km"]),
        ),
        measure=MeasureSettings(
            drag_threshold_px=float(data["measure"]["drag_threshold_px"]),
            line=_line(data["measure"]["line"]),
            edge=_line(data["measure"]["edge"]),
            dot_size=float(data["measure"]["dot_size"]),
            text_scale=float(data["measure"]["text_scale"]),
        ),
        collect=CollectSettings(
            fill=parse_color(data["collect"]["fill"]),
            outline=_line(data["collect"]["outline"]),
        ),
        styles={
            name: _style(name, table, registry, source)
            for name, table in data.get("layers", {}).items()
        },
    )


def _view(
    data: dict[str, Any],
    registry: Registry,
    dataset_layers: Collection[str],
    source: str,
) -> ViewSettings:
    view = data["view"]
    layer = _start_layer(view["layer"], registry, dataset_layers)
    if layer is None:
        raise ValueError(f"{source}: the dataset has no layers to show")
    return ViewSettings(
        layer=layer,
        day=int(view["day"]),
        day_step=int(view["day_step"]),
        legend_max=int(view["legend_max"]),
        fit_margin=float(view["fit_margin"]),
        show_fps=data.get("window", {}).get("show_fps", True),
        show_help=view.get("show_help", True),
        tile_opacity_steps=tuple(
            float(step) for step in data["underlay"]["tile_opacity_steps"]
        ),
    )


def _line(table: dict[str, Any]) -> LineStyle:
    """Read color, thickness and an optional dash_km / gap_km pair."""
    dash = None
    if "dash_km" in table:
        dash = (float(table["dash_km"]), float(table["gap_km"]))
    return LineStyle(
        color=parse_color(table["color"]),
        thickness=float(table["thickness"]),
        dash=dash,
    )


def _floats(table: dict[str, Any]) -> dict[str, float]:
    return {name: float(value) for name, value in table.items()}


def _start_layer(
    layer: str, registry: Registry, dataset_layers: Collection[str]
) -> str | None:
    """The configured layer, or else the dataset's first in registry order (D3)."""
    if layer in dataset_layers:
        return layer
    return next((name for name in registry.layers if name in dataset_layers), None)


def _style(
    name: str, table: dict[str, str], registry: Registry, source: str
) -> LayerStyle:
    where = f"{source}: [layers.{name}]"
    if name not in registry.layers:
        raise ValueError(f"{where}: layer {name!r} is not in the registry")
    definition = registry.layers[name]
    if definition.kind is ValueKind.NUM:
        if set(table) != {"low", "high"}:
            raise ValueError(f"{where}: a num layer style has exactly low and high")
        return LayerStyle(
            low=parse_color(table["low"]), high=parse_color(table["high"])
        )
    for key in table:
        _check_key(definition, key, where)
    return LayerStyle(colors={key: parse_color(value) for key, value in table.items()})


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
