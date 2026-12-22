"""
Load application settings from TOML configuration (``app.toml``).

The packaged ``app.toml`` (next to this module) is used unless another file
is given. Relative paths are resolved from the app folder,
``apps/saskan_grid/``.
"""

from dataclasses import dataclass
from pathlib import Path

from saskan_grid.infrastructure.config.toml_config import read_config

DEFAULT_CONFIG_NAME = "app.toml"
DEFAULT_ASSET_FOLDER = "assets"
DEFAULT_LANGUAGE = "en"
DEFAULT_CLIPBOARD = ("xclip", "-selection", "clipboard")

# apps/saskan_grid/, found from src/saskan_grid/infrastructure/config/.
APP_DIR = Path(__file__).resolve().parents[4]


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Application settings.

    Attributes:
        map_data_root: Folder holding registry.toml, the glossary folder
            and dataset folders.
        dataset: Name of the dataset folder to load.
        asset_folder: Ursina's asset folder (fonts, textures, models).
        language: Glossary language, e.g. "en".
        clipboard: Command that reads text on standard input and puts it on
            the clipboard; empty for none (DD-015 D14).
    """

    map_data_root: Path
    dataset: str
    asset_folder: Path = APP_DIR / DEFAULT_ASSET_FOLDER
    language: str = DEFAULT_LANGUAGE
    clipboard: tuple[str, ...] = DEFAULT_CLIPBOARD

    @property
    def registry_path(self) -> Path:
        """The property registry file."""
        return self.map_data_root / "registry.toml"

    @property
    def dataset_path(self) -> Path:
        """The active dataset folder."""
        return self.map_data_root / self.dataset

    @property
    def glossary_path(self) -> Path:
        """The glossary file for the configured language."""
        return self.map_data_root / "glossary" / f"{self.language}.toml"


def load_app_config(path: Path | None = None) -> AppConfig:
    """
    Load application settings.

    Args:
        path: Config file to read; defaults to the packaged app.toml.

    Raises:
        ValueError: If the file cannot be read or parsed, or does not match
            ``app.schema.json``. The message names the file and the field.
    """
    _, data = read_config(DEFAULT_CONFIG_NAME, path)
    map_data = data["map_data"]
    ursina = data.get("ursina", {})
    i18n = data.get("i18n", {})
    clipboard = data.get("clipboard", {})
    return AppConfig(
        map_data_root=_resolve(Path(map_data["root"])),
        dataset=map_data["dataset"],
        asset_folder=_resolve(Path(ursina.get("asset_folder", DEFAULT_ASSET_FOLDER))),
        language=i18n.get("language", DEFAULT_LANGUAGE),
        clipboard=tuple(clipboard.get("command", DEFAULT_CLIPBOARD)),
    )


def _resolve(path: Path) -> Path:
    return path if path.is_absolute() else APP_DIR / path
