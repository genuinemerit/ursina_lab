"""Saskan Grid - application entry point: wires config, data and views."""

from pathlib import Path

from panda3d.core import getModelPath
from ursina import Ursina, application, color, window

from saskan_grid.domain.services.layout import hexes_in_extent
from saskan_grid.infrastructure.config import load_app_config, load_display_settings
from saskan_grid.infrastructure.map_data import load_configured_map
from saskan_grid.presentation.camera.top_down import place_top_down
from saskan_grid.presentation.controllers.view_controller import (
    ViewController,
    Views,
)
from saskan_grid.presentation.entities.border_view import BorderView
from saskan_grid.presentation.entities.grid_view import GridView
from saskan_grid.presentation.entities.hud import Hud
from saskan_grid.presentation.entities.inspector_panel import InspectorPanel
from saskan_grid.presentation.entities.selection_view import SelectionView
from saskan_grid.presentation.frame import FrameBuilder
from saskan_grid.presentation.hud_content import HudWriter
from saskan_grid.presentation.inspector_content import InspectorWriter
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


def main() -> None:
    """Load the configured map and show it."""
    app_config = load_app_config()
    world = load_configured_map()
    settings = load_display_settings(world.registry, world.dataset.layers)
    dataset = world.dataset
    tiles = hexes_in_extent(dataset.spec, dataset.extent)

    set_asset_folder(app_config.asset_folder)
    app = Ursina(title="Saskan Grid", borderless=False, fullscreen=False)
    window.exit_button.visible = False
    view = settings.view
    window.fps_counter.enabled = view.show_fps
    window.color = color.rgba(*settings.palette.background)

    place_top_down(dataset.spec, dataset.extent, view.fit_margin)
    ViewController(
        FrameBuilder(
            HudWriter(dataset, world.glossary, view.legend_max),
            tuple(tiles),
            settings,
            InspectorWriter(
                dataset, world.glossary, world.layer_order, settings.inspector.origin
            ),
        ),
        Views(
            GridView(dataset.spec, tiles, settings.palette),
            Hud(),
            BorderView(),
            SelectionView(dataset.spec, settings.selection),
            InspectorPanel(settings.inspector, leave_fps_room=view.show_fps),
        ),
        settings.keys,
        ViewState.start(world.layer_order, view.layer, view.day, view.day_step),
    )
    app.run()


if __name__ == "__main__":
    main()
