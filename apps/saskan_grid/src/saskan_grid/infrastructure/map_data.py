"""
Wire configuration and the data layer together to load the active dataset.
"""

from pathlib import Path

from saskan_grid.data.repositories.map_repository import load_dataset, load_registry
from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.infrastructure.config.app_config import load_app_config
from saskan_grid.infrastructure.config.grid_config import load_grid_level


def load_configured_dataset(
    app_config: Path | None = None, grid_config: Path | None = None
) -> Dataset:
    """
    Load the dataset named in app.toml, using grid levels from grid.toml.

    Args:
        app_config: Another app.toml to use instead of the packaged one.
        grid_config: Another grid.toml to use instead of the packaged one.

    Raises:
        ValueError: If any config or data file is missing, malformed or
            inconsistent. The message names the file.
    """
    settings = load_app_config(app_config)

    def spec_for_level(level: str) -> GridSpec:
        return load_grid_level(level, grid_config).spec

    registry = load_registry(settings.registry_path)
    return load_dataset(settings.dataset_path, registry, spec_for_level)
