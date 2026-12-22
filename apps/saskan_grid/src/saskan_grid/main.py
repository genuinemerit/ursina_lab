"""Saskan Grid - application entry point: wires config, data and views."""

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from panda3d.core import getModelPath
from ursina import Ursina, application, camera, color, window

from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.services.alignment import image_extent
from saskan_grid.domain.services.layout import hexes_in_extent
from saskan_grid.domain.services.levels import children_of, patch
from saskan_grid.infrastructure.config import (
    level_below,
    load_display_settings,
    load_grid_level,
)
from saskan_grid.infrastructure.map_data import ConfiguredMap, load_configured_map
from saskan_grid.infrastructure.tile_export import TileExporter
from saskan_grid.presentation.camera_state import CameraState, camera_limits
from saskan_grid.presentation.controllers.camera_controller import CameraController
from saskan_grid.presentation.controllers.level_switcher import Level, LevelSwitcher
from saskan_grid.presentation.controllers.view_controller import (
    ViewController,
    Views,
)
from saskan_grid.presentation.entities.border_view import BorderView
from saskan_grid.presentation.entities.collection_view import CollectionView
from saskan_grid.presentation.entities.grid_view import GridView
from saskan_grid.presentation.entities.help_panel import HelpPanel
from saskan_grid.presentation.entities.hud import Hud
from saskan_grid.presentation.entities.inspector_panel import InspectorPanel
from saskan_grid.presentation.entities.measure_view import MeasureView
from saskan_grid.presentation.entities.north_arrow import NorthArrow
from saskan_grid.presentation.entities.parent_outline import ParentOutline
from saskan_grid.presentation.entities.selection_view import SelectionView
from saskan_grid.presentation.entities.underlay_view import UnderlayView
from saskan_grid.presentation.frame import FrameBuilder
from saskan_grid.presentation.help_content import HelpWriter
from saskan_grid.presentation.hud_content import HudWriter, level_note
from saskan_grid.presentation.inspector_content import InspectorWriter
from saskan_grid.presentation.measure import DragTracker
from saskan_grid.presentation.scene import padded, union
from saskan_grid.presentation.style import DisplaySettings
from saskan_grid.presentation.view_state import ViewState


def set_asset_folder(folder: Path) -> None:
    """
    Point Ursina at the project's asset folder (DD-006 D11).

    Ursina sets its asset folder at import from the running script's folder,
    which is ``.venv/bin`` under ``poetry run``. This must run before
    ``Ursina()`` is created.
    """
    folder = folder.resolve()
    application.asset_folder = folder
    application.scenes_folder = folder / "scenes/"
    application.scripts_folder = folder / "scripts/"
    application.fonts_folder = folder / "fonts/"
    application.textures_compressed_folder = folder / "textures_compressed/"
    application.models_compressed_folder = folder / "models_compressed/"
    getModelPath().append_path(str(folder))


def show_underlay(dataset: Dataset, map_data_root: Path) -> Extent | None:
    """Draw the dataset's underlay image, if any; return the extent it covers."""
    image = dataset.underlay_image
    if image is None:
        return None
    extent = image_extent(image)
    UnderlayView(map_data_root / image.file, extent)
    return extent


def start_camera(
    dataset: Dataset,
    settings: DisplaySettings,
    glossary: Glossary,
    underlay: Extent | None,
) -> CameraController:
    """
    Fit the dataset in view, straight down, and hand the camera to its controller.

    The extent bounds hex centres, so it is padded by one circumradius to fit
    whole hexes. The camera may roam that area and the underlay's (DD-010 D7);
    its farthest distance is measured from the view that fits both.
    """
    area = padded(dataset.extent, dataset.spec.circumradius_km)
    roam = area if underlay is None else union(area, underlay)
    margin = settings.view.fit_margin
    start = CameraState.fitted(area, camera.fov, window.aspect_ratio, margin)
    whole = CameraState.fitted(roam, camera.fov, window.aspect_ratio, margin)
    return CameraController(
        start,
        camera_limits(settings.camera, whole, roam),
        settings,
        NorthArrow(glossary.text("ui.north")),
    )


def build_level(
    world: ConfiguredMap,
    dataset: Dataset,
    tiles: Sequence[HexCoord],
    settings: DisplaySettings,
    parent: HexCoord | None = None,
) -> Level:
    """Build the frames, grid and selection marks of one level's tiles."""
    glossary = world.glossary
    frames = FrameBuilder(
        HudWriter(
            dataset,
            glossary,
            settings.view.legend_max,
            level_note(glossary, dataset.spec, parent),
        ),
        tuple(tiles),
        settings,
        InspectorWriter(
            dataset, glossary, world.layer_order, settings.inspector.origin
        ),
    )
    return Level(
        frames,
        GridView(dataset.spec, tiles, settings.palette),
        SelectionView(dataset.spec, settings.selection),
        frozenset(tiles),
    )


def patch_maker(
    world: ConfiguredMap, settings: DisplaySettings, child_spec: GridSpec
) -> Callable[[HexCoord], Level]:
    """Return a builder for one tile's patch of finer tiles (DD-014 D4)."""

    def make(parent: HexCoord) -> Level:
        dataset = patch(world.dataset, parent, child_spec)
        tiles = children_of(parent, world.dataset.spec, child_spec)
        return build_level(world, dataset, tiles, settings, parent)

    return make


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Read the command line: ``--dataset NAME`` overrides app.toml (DD-011 D4)."""
    parser = argparse.ArgumentParser(
        prog="saskan-grid", description="Show the Saskan Lands on a hex grid."
    )
    parser.add_argument(
        "--dataset",
        help="dataset folder to show, inside the map data root "
        "(default: the one app.toml names)",
    )
    return parser.parse_args(argv)


def main() -> None:
    """Load the configured map and show it; report bad config or data in one line."""
    args = parse_args()
    try:
        world = load_configured_map(dataset=args.dataset)
        settings = load_display_settings(world.registry, world.dataset.layers)
        # Patches show the next finer level in grid.toml (DD-014 D1).
        child_spec = load_grid_level(level_below(world.dataset.spec.level)).spec
    except ValueError as exc:
        sys.exit(
            f"saskan-grid: {exc}\n"
            "(saskan-check-data checks the map data without opening the app.)"
        )
    show(world, settings, child_spec)


def show(world: ConfiguredMap, settings: DisplaySettings, child_spec: GridSpec) -> None:
    """Open the window, build the views and run until the window closes."""
    dataset = world.dataset
    tiles = hexes_in_extent(dataset.spec, dataset.extent)
    set_asset_folder(world.app.asset_folder)
    app = Ursina(title="Saskan Grid", borderless=False, fullscreen=False)
    window.exit_button.visible = False
    view = settings.view
    window.fps_counter.enabled = view.show_fps
    window.color = color.rgba(*settings.palette.background)

    underlay = show_underlay(dataset, world.app.map_data_root)
    camera_controller = start_camera(dataset, settings, world.glossary, underlay)
    ViewController(
        LevelSwitcher(
            build_level(world, dataset, tiles, settings),
            patch_maker(world, settings, child_spec),
            camera_controller,
            ParentOutline(dataset.spec, settings.levels.parent_outline),
            settings,
        ),
        Views(
            Hud(),
            BorderView(),
            InspectorPanel(settings.inspector, leave_fps_room=view.show_fps),
            HelpPanel(
                HelpWriter(world.glossary).content(settings.keys), view.show_help
            ),
            MeasureView(settings.measure),
            CollectionView(dataset.spec, settings.collect),
        ),
        settings.keys,
        ViewState.start(
            world.layer_order, view.layer, view.day, view.day_step
        ).with_tile_opacities(view.tile_opacity_steps),
        DragTracker(settings.measure.drag_threshold_px),
        TileExporter(world.app.dataset_path, dataset.spec.level, world.app.clipboard),
    )
    app.run()


if __name__ == "__main__":
    main()
