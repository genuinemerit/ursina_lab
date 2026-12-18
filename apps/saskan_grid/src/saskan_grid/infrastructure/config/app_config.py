"""
Load application settings from TOML configuration (``app.toml``).

The packaged ``app.toml`` (next to this module) is used unless another file
is given. Relative paths are resolved from the app folder,
``apps/saskan_grid/``.
"""

from dataclasses import dataclass
from pathlib import Path

from saskan_grid.infrastructure.config.toml_config import read_config, text

DEFAULT_CONFIG_NAME = "app.toml"

# apps/saskan_grid/, found from src/saskan_grid/infrastructure/config/.
APP_DIR = Path(__file__).resolve().parents[4]


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Application settings.

    Attributes:
        map_data_root: Folder holding registry.toml and dataset folders.
        dataset: Name of the dataset folder to load.
    """

    map_data_root: Path
    dataset: str

    @property
    def registry_path(self) -> Path:
        """The property registry file."""
        return self.map_data_root / "registry.toml"

    @property
    def dataset_path(self) -> Path:
        """The active dataset folder."""
        return self.map_data_root / self.dataset


def load_app_config(path: Path | None = None) -> AppConfig:
    """
    Load application settings.

    Args:
        path: Config file to read; defaults to the packaged app.toml.

    Raises:
        ValueError: If the file cannot be read or parsed, or a setting is
            missing or invalid. The message names the file and the field.
    """
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    table = data.get("map_data")
    if not isinstance(table, dict):
        raise ValueError(f"{source}: no [map_data] table")
    root = Path(text(table, "root", "map_data", source))
    dataset = text(table, "dataset", "map_data", source)
    if Path(dataset).name != dataset:
        raise ValueError(
            f"{source}: [map_data] dataset must be a folder name, got {dataset!r}"
        )
    return AppConfig(root if root.is_absolute() else APP_DIR / root, dataset)
