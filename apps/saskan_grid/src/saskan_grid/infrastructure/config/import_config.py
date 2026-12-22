"""
Load the importer settings: land/water (``import_land_water.toml``, DD-012
D9) and polity borders (``import_polities.toml`` and others like it,
DD-018 D7, DD-019 D1).

The packaged file (next to this module) is used unless another is given.
"""

from pathlib import Path
from typing import Any

from saskan_grid.infrastructure.config.toml_config import read_config
from saskan_grid.infrastructure.importers.settings import (
    ColourBounds,
    LandWaterSettings,
    LineSettings,
    MaskSettings,
    PolitySettings,
    Seed,
    SurfaceSettings,
)

DEFAULT_CONFIG_NAME = "import_land_water.toml"


def load_land_water_settings(path: Path | None = None) -> LandWaterSettings:
    """
    Load the land/water import settings.

    Ranges and types are checked by ``import_land_water.schema.json``; here
    only odd sizes and the order of each min / max pair. Whole numbers may be
    written ``7`` or ``7.0``.

    Raises:
        ValueError: If the file cannot be read or a setting is missing or
            invalid. The message names the file and the field.
    """
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    mask, surface, preview = data["mask"], data["surface"], data["preview"]
    for name in ("fill_px", "min_width_px"):
        if mask[name] % 2 == 0:
            raise ValueError(f"{source}: [mask] {name} must be odd")
    return LandWaterSettings(
        mask=MaskSettings(
            colour=_colour(data["water_colour"], source),
            fill_px=int(mask["fill_px"]),
            min_width_px=int(mask["min_width_px"]),
        ),
        surface=_surface(surface, source),
        preview_width_px=int(preview["width_px"]),
        preview_colours=int(preview["colours"]),
    )


def _colour(table: dict[str, Any], source: str) -> ColourBounds:
    """Return the water colour bounds, each pair in order."""
    bounds = ColourBounds(
        hue_min_deg=float(table["hue_min_deg"]),
        hue_max_deg=float(table["hue_max_deg"]),
        saturation_min=int(table["saturation_min"]),
        saturation_max=int(table["saturation_max"]),
        value_min=int(table["value_min"]),
        value_max=int(table["value_max"]),
    )
    for low, high, name in (
        (bounds.hue_min_deg, bounds.hue_max_deg, "hue"),
        (bounds.saturation_min, bounds.saturation_max, "saturation"),
        (bounds.value_min, bounds.value_max, "value"),
    ):
        if low > high:
            raise ValueError(f"{source}: [water_colour] {name} minimum exceeds maximum")
    return bounds


def _surface(table: dict[str, Any], source: str) -> SurfaceSettings:
    """Return the surface thresholds, land below water."""
    settings = SurfaceSettings(
        fraction_step=float(table["fraction_step"]),
        land_below=float(table["land_below"]),
        water_from=float(table["water_from"]),
    )
    if settings.land_below > settings.water_from:
        raise ValueError(f"{source}: [surface] land_below must not exceed water_from")
    return settings


POLITY_CONFIG_NAME = "import_polities.toml"
CONFIG_DIR = Path(__file__).parent


def polity_settings_path(name: str | None) -> Path | None:
    """
    Return the polity settings file a ``--settings`` value names (DD-019 D1).

    None means the packaged ``import_polities.toml`` (returns None). A bare
    name is a file in this package's folder, with ``.toml`` added if missing;
    a name containing ``/`` is a path, used as given.

    Example:
        >>> polity_settings_path("import_polities_regions").name
        'import_polities_regions.toml'
        >>> polity_settings_path("maps/lands.toml").as_posix()
        'maps/lands.toml'
    """
    if name is None:
        return None
    if "/" in name:
        return Path(name)
    return CONFIG_DIR / (name if name.endswith(".toml") else f"{name}.toml")


def load_polity_settings(path: Path | None = None) -> PolitySettings:
    """
    Load polity border import settings (DD-018 D7): the packaged file, or
    another one (DD-019 D1). Every settings file uses the same schema.

    Shapes and ranges are checked by ``import_polities.schema.json``; here
    only the odd line thickening and the order of each seed box's edges.

    Raises:
        ValueError: If the file cannot be read or a setting is missing or
            invalid. The message names the file and the field.
    """
    source, data = read_config(POLITY_CONFIG_NAME, path)
    lines, tiles, preview = data["lines"], data["tiles"], data["preview"]
    if lines["close_px"] % 2 == 0:
        raise ValueError(f"{source}: [lines] close_px must be odd")
    return PolitySettings(
        source=data["source"],
        scale=float(data["scale"]),
        lines=LineSettings(
            darker_by=int(lines["darker_by"]),
            value_max=int(lines["value_max"]),
            close_px=int(lines["close_px"]),
            edge_px=int(lines["edge_px"]),
        ),
        min_land_share=float(tiles["min_land_share"]),
        review_below=float(tiles["review_below"]),
        seeds=tuple(
            _seed(entry, index, source)
            for index, entry in enumerate(data["seeds"], start=1)
        ),
        preview_width_px=int(preview["width_px"]),
        preview_colours=int(preview["colours"]),
    )


def _seed(entry: dict[str, Any], index: int, source: str) -> Seed:
    """Return one seed, its boxes checked."""
    boxes = tuple(
        (left, top, right, bottom)
        for left, top, right, bottom in entry.get("box_px", [])
    )
    for left, top, right, bottom in boxes:
        if not (left < right and top < bottom):
            raise ValueError(
                f"{source}: seed {index} ({entry['polity']}) box "
                f"{[left, top, right, bottom]} must have left < right and "
                "top < bottom"
            )
    return Seed(
        polity=entry["polity"],
        at_px=tuple((x, y) for x, y in entry.get("at_px", [])),
        box_px=boxes,
    )
