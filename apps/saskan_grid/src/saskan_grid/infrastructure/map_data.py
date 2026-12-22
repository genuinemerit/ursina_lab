"""
Wire configuration and the data layer together to load the active map:
the registry, the dataset and the glossary.
"""

from dataclasses import dataclass, replace
from pathlib import Path

from saskan_grid.data.repositories.glossary_repository import load_glossary
from saskan_grid.data.repositories.map_repository import load_dataset, load_registry
from saskan_grid.domain.models.dataset import Dataset
from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.registry import Registry
from saskan_grid.infrastructure.config.app_config import AppConfig, load_app_config
from saskan_grid.infrastructure.config.grid_config import load_grid_level


@dataclass(frozen=True, slots=True)
class ConfiguredMap:
    """The registry, dataset and glossary named in app.toml, and its settings."""

    registry: Registry
    dataset: Dataset
    glossary: Glossary
    app: AppConfig

    @property
    def layer_order(self) -> tuple[str, ...]:
        """The dataset's layer names, in registry order."""
        return tuple(
            name for name in self.registry.layers if name in self.dataset.layers
        )


def load_configured_map(
    app_config: Path | None = None,
    grid_config: Path | None = None,
    dataset: str | None = None,
) -> ConfiguredMap:
    """
    Load the registry, the dataset named in app.toml, and the glossary for
    the configured language, using grid levels from grid.toml.

    Args:
        app_config: Another app.toml to use instead of the packaged one.
        grid_config: Another grid.toml to use instead of the packaged one.
        dataset: A dataset folder to load instead of the one app.toml names.

    Raises:
        ValueError: If any config or data file is missing, malformed or
            inconsistent. The message names the file.
    """
    settings = _with_dataset(load_app_config(app_config), dataset)
    registry, loaded = _load(settings, grid_config)
    return ConfiguredMap(
        registry, loaded, load_glossary(settings.glossary_path), settings
    )


def load_configured_dataset(
    app_config: Path | None = None,
    grid_config: Path | None = None,
    dataset: str | None = None,
) -> Dataset:
    """
    Load the dataset named in app.toml, using grid levels from grid.toml.

    Args:
        app_config: Another app.toml to use instead of the packaged one.
        grid_config: Another grid.toml to use instead of the packaged one.
        dataset: A dataset folder to load instead of the one app.toml names.

    Raises:
        ValueError: If any config or data file is missing, malformed or
            inconsistent. The message names the file.
    """
    return _load(_with_dataset(load_app_config(app_config), dataset), grid_config)[1]


def dataset_folder(app_config: Path | None = None, dataset: str | None = None) -> Path:
    """
    Return the folder of the dataset named in app.toml, or of another one.

    Args:
        app_config: Another app.toml to use instead of the packaged one.
        dataset: A dataset folder name to use instead of the one app.toml names.

    Raises:
        ValueError: If app.toml is missing or malformed.
    """
    return _with_dataset(load_app_config(app_config), dataset).dataset_path


def _with_dataset(settings: AppConfig, dataset: str | None) -> AppConfig:
    return settings if dataset is None else replace(settings, dataset=dataset)


def _load(settings: AppConfig, grid_config: Path | None) -> tuple[Registry, Dataset]:
    def spec_for_level(level: str) -> GridSpec:
        return load_grid_level(level, grid_config).spec

    registry = load_registry(settings.registry_path)
    return registry, load_dataset(settings.dataset_path, registry, spec_for_level)
