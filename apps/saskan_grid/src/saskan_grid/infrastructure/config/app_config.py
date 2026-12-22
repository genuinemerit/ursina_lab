"""
Load application settings from TOML configuration (``app.toml``).

The packaged ``app.toml`` (next to this module) is used unless another file
is given. Relative paths are resolved from the app folder,
``apps/saskan_grid/``.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from saskan_grid.infrastructure.config.toml_config import read_config, text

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
        ValueError: If the file cannot be read or parsed, or a setting is
            missing or invalid. The message names the file and the field.
    """
    source, data = read_config(DEFAULT_CONFIG_NAME, path)
    table = data.get("map_data")
    if not isinstance(table, dict):
        raise ValueError(f"{source}: no [map_data] table")
    root = Path(text(table, "root", "map_data", source))
    dataset = _name(table, "dataset", "map_data", source)
    ursina = _table(data, "ursina", source)
    assets = DEFAULT_ASSET_FOLDER
    if "asset_folder" in ursina:
        assets = text(ursina, "asset_folder", "ursina", source)
    i18n = _table(data, "i18n", source)
    language = DEFAULT_LANGUAGE
    if "language" in i18n:
        language = _name(i18n, "language", "i18n", source)
    return AppConfig(
        map_data_root=_resolve(root),
        dataset=dataset,
        asset_folder=_resolve(Path(assets)),
        language=language,
        clipboard=_command(_table(data, "clipboard", source), source),
    )


def _command(table: dict[str, Any], source: str) -> tuple[str, ...]:
    """Return the clipboard command, or the default if none is set."""
    if "command" not in table:
        return DEFAULT_CLIPBOARD
    command = table["command"]
    if not isinstance(command, list) or not all(
        isinstance(part, str) and part for part in command
    ):
        raise ValueError(
            f"{source}: [clipboard] command must be a list of words, "
            'e.g. ["xclip", "-selection", "clipboard"]'
        )
    return tuple(command)


def _resolve(path: Path) -> Path:
    return path if path.is_absolute() else APP_DIR / path


def _table(data: dict[str, Any], name: str, source: str) -> dict[str, Any]:
    """Return an optional table, or {} if it is absent."""
    table = data.get(name, {})
    if not isinstance(table, dict):
        raise ValueError(f"{source}: [{name}] must be a table")
    return table


def _name(table: dict[str, Any], name: str, table_name: str, source: str) -> str:
    """Return a string field that must be a plain file or folder name."""
    value = text(table, name, table_name, source)
    if Path(value).name != value:
        raise ValueError(
            f"{source}: [{table_name}] {name} must be a plain name, got {value!r}"
        )
    return value
