"""
Load display settings from TOML configuration (``display.toml``, DD-006).

The packaged ``display.toml`` (next to this module) is used unless another
file is given. Layer styles are checked against the registry, and the
starting layer against the dataset's layers.
"""

from collections.abc import Collection
from pathlib import Path
from typing import Any

from saskan_grid.domain.models.registry import NONE, LayerDef, Registry, ValueKind
from saskan_grid.domain.models.tag import tag
from saskan_grid.infrastructure.config.toml_config import number, read_config, text
from saskan_grid.presentation.style import (
    DisplaySettings,
    KeySettings,
    LayerStyle,
    Palette,
    Rgba,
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
    view = _view(_table(data, "view", source), dataset_layers, source)
    keys = _table(data, "keys", source)
    colors = _table(data, "colors", source)
    layers = data.get("layers", {})
    if not isinstance(layers, dict):
        raise ValueError(f"{source}: [layers] must be a table")
    return DisplaySettings(
        view=view,
        keys=KeySettings(
            *(
                text(keys, name, "keys", source)
                for name in ("next_layer", "previous_layer", "day_forward", "day_back")
            )
        ),
        palette=Palette(
            background=_color(colors, "background", "colors", source),
            outline=_color(colors, "outline", "colors", source),
            no_data=_color(colors, "no_data", "colors", source),
            outline_thickness=_positive(colors, "outline_thickness", "colors", source),
        ),
        styles={
            name: _style(name, table, registry, source)
            for name, table in layers.items()
        },
    )


def _table(data: dict[str, Any], name: str, source: str) -> dict[str, Any]:
    table = data.get(name)
    if not isinstance(table, dict):
        raise ValueError(f"{source}: no [{name}] table")
    return table


def _integer(table: dict[str, Any], name: str, table_name: str, source: str) -> int:
    value = number(table, name, table_name, source)
    if isinstance(table[name], float):
        raise ValueError(
            f"{source}: [{table_name}] {name} must be a whole number, "
            f"got {table[name]!r}"
        )
    return int(value)


def _positive(table: dict[str, Any], name: str, table_name: str, source: str) -> float:
    value = number(table, name, table_name, source)
    if value <= 0:
        raise ValueError(f"{source}: [{table_name}] {name} must be positive")
    return value


def _view(
    table: dict[str, Any], dataset_layers: Collection[str], source: str
) -> ViewSettings:
    layer = text(table, "layer", "view", source)
    if layer not in dataset_layers:
        raise ValueError(
            f"{source}: [view] layer {layer!r} is not in the dataset; "
            f"choose one of {', '.join(sorted(dataset_layers))}"
        )
    day_step = _integer(table, "day_step", "view", source)
    legend_max = _integer(table, "legend_max", "view", source)
    for name, value in (("day_step", day_step), ("legend_max", legend_max)):
        if value <= 0:
            raise ValueError(f"{source}: [view] {name} must be positive")
    fit_margin = number(table, "fit_margin", "view", source)
    if fit_margin < 1:
        raise ValueError(f"{source}: [view] fit_margin must be at least 1")
    return ViewSettings(
        layer=layer,
        day=_integer(table, "day", "view", source),
        day_step=day_step,
        legend_max=legend_max,
        fit_margin=fit_margin,
    )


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
