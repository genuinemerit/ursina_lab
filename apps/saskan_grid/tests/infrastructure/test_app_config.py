"""Tests for app.toml and loading the configured dataset."""

from pathlib import Path

import pytest

from saskan_grid.domain.models import GridSpec, HexCoord
from saskan_grid.domain.services import layer_on_day
from saskan_grid.infrastructure.config import AppConfig, load_app_config
from saskan_grid.infrastructure.config.app_config import APP_DIR
from saskan_grid.infrastructure.map_data import load_configured_dataset

MARSH = HexCoord(-2, 1, 1)


def write(tmp_path: Path, text: str, name: str = "app.toml") -> Path:
    """Write a config file and return its path."""
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


class TestAppConfig:
    """Loading app.toml."""

    def test_packaged(self) -> None:
        """The shipped config points at the test bed in apps/saskan_grid/map_data."""
        config = load_app_config()
        assert config == AppConfig(APP_DIR / "map_data", "testbed")
        assert config.registry_path == APP_DIR / "map_data" / "registry.toml"
        assert config.dataset_path.is_dir()
        assert APP_DIR.name == "saskan_grid"

    def test_absolute_root(self, tmp_path: Path) -> None:
        """An absolute root is used as given."""
        path = write(tmp_path, f'[map_data]\nroot = "{tmp_path}"\ndataset = "x"\n')
        assert load_app_config(path).map_data_root == tmp_path

    def test_relative_root(self, tmp_path: Path) -> None:
        """A relative root is resolved from apps/saskan_grid/."""
        path = write(tmp_path, '[map_data]\nroot = "other"\ndataset = "x"\n')
        assert load_app_config(path).map_data_root == APP_DIR / "other"

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("title = 'x'\n", r"no \[map_data\] table"),
            ('[map_data]\ndataset = "x"\n', "is missing root"),
            ('[map_data]\nroot = "r"\ndataset = ""\n', "non-empty string"),
            ('[map_data]\nroot = "r"\ndataset = 3\n', "non-empty string"),
            ('[map_data]\nroot = "r"\ndataset = "a/b"\n', "folder name"),
        ],
    )
    def test_errors(self, tmp_path: Path, text: str, message: str) -> None:
        """Bad settings raise ValueError naming the field."""
        with pytest.raises(ValueError, match=message):
            load_app_config(write(tmp_path, text))


class TestConfiguredDataset:
    """The test bed, loaded through app.toml and grid.toml."""

    def test_testbed(self) -> None:
        """The test bed loads with 144 hexes and all four layers."""
        dataset = load_configured_dataset()
        assert dataset.spec == GridSpec("L0", 40.0)
        assert set(dataset.layers) == {
            "surface",
            "landform",
            "water_fraction",
            "elevation_m",
        }
        surface = layer_on_day(dataset.layers["surface"], 0)
        assert len(surface) == 144
        assert set(surface.values()) == {"land", "water", "mixed"}

    def test_drained_marsh(self) -> None:
        """The marsh is basin until day 500, then plains."""
        landform = load_configured_dataset().layers["landform"]
        assert layer_on_day(landform, 499)[MARSH] == "basin"
        assert layer_on_day(landform, 500)[MARSH] == "plains"

    def test_custom_configs(self, tmp_path: Path) -> None:
        """Other app.toml and grid.toml files are honoured."""
        app = write(
            tmp_path,
            f'[map_data]\nroot = "{APP_DIR / "map_data"}"\ndataset = "testbed"\n',
        )
        grid = write(
            tmp_path,
            "[levels.L0]\nacross_flats_km = 40.0\n[levels.L0.extent]\n"
            "min_x_km = -1.0\nmin_y_km = -1.0\nmax_x_km = 1.0\nmax_y_km = 1.0\n",
            "grid.toml",
        )
        assert load_configured_dataset(app, grid).layers

    def test_missing_dataset(self, tmp_path: Path) -> None:
        """A dataset folder that does not exist is reported."""
        app = write(
            tmp_path,
            f'[map_data]\nroot = "{APP_DIR / "map_data"}"\ndataset = "absent"\n',
        )
        with pytest.raises(ValueError, match=r"absent/dataset\.toml: cannot read"):
            load_configured_dataset(app)
