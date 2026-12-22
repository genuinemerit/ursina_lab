"""Tests for app.toml and loading the configured dataset."""

from pathlib import Path

import pytest

from saskan_grid.domain.models import (
    District,
    GridSpec,
    HexCoord,
    Polity,
    PolityLevel,
)
from saskan_grid.domain.services import (
    districts_at,
    hexes_in_extent,
    image_extent,
    layer_on_day,
    name_on_day,
    polity_at,
)
from saskan_grid.infrastructure.config import (
    AppConfig,
    load_app_config,
    load_display_settings,
)
from saskan_grid.infrastructure.config.app_config import APP_DIR, DEFAULT_CLIPBOARD
from saskan_grid.infrastructure.map_data import (
    load_configured_dataset,
    load_configured_map,
)

MARSH = HexCoord(-2, 1, 1)
KAHILAQOR = HexCoord(0, -1, 1)
EAST_KOMIKOL = HexCoord(-1, 5, -4)
KRUNKINOTTO = HexCoord(3, 4, -7)
MOUNTAIN = HexCoord(-6, 0, 6)
SEA = HexCoord(5, 0, -5)
DISTRICT_OVERLAP = HexCoord(0, -3, 3)
LAND, REGION, PROVINCE = PolityLevel.LAND, PolityLevel.REGION, PolityLevel.PROVINCE


def write(tmp_path: Path, text: str, name: str = "app.toml") -> Path:
    """Write a config file and return its path."""
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


class TestAppConfig:
    """Loading app.toml."""

    def test_packaged(self) -> None:
        """The shipped config points at the scratch dataset in map_data."""
        config = load_app_config()
        assert config == AppConfig(APP_DIR / "map_data", "scratch")
        assert config.registry_path == APP_DIR / "map_data" / "registry.toml"
        assert config.dataset_path.is_dir()
        assert APP_DIR.name == "saskan_grid"

    def test_packaged_ursina_and_i18n(self) -> None:
        """The shipped config sets the asset folder and English."""
        config = load_app_config()
        assert config.asset_folder == APP_DIR / "assets"
        assert config.asset_folder.is_dir()
        assert config.glossary_path == APP_DIR / "map_data" / "glossary" / "en.toml"

    def test_optional_tables(self, tmp_path: Path) -> None:
        """[ursina] and [i18n] are optional, and their fields too."""
        base = '[map_data]\nroot = "r"\ndataset = "x"\n'
        for extra in ("", "[ursina]\n[i18n]\n"):
            config = load_app_config(write(tmp_path, base + extra))
            assert config.asset_folder == APP_DIR / "assets"
            assert config.language == "en"

    def test_custom_ursina_and_i18n(self, tmp_path: Path) -> None:
        """Another asset folder and language are honoured."""
        text = (
            '[map_data]\nroot = "r"\ndataset = "x"\n'
            f'[ursina]\nasset_folder = "{tmp_path}"\n[i18n]\nlanguage = "fr"\n'
        )
        config = load_app_config(write(tmp_path, text))
        assert config.asset_folder == tmp_path
        assert config.glossary_path.name == "fr.toml"

    def test_clipboard(self, tmp_path: Path) -> None:
        """[clipboard] command defaults to xclip; another is honoured."""
        base = '[map_data]\nroot = "r"\ndataset = "x"\n'
        assert load_app_config(write(tmp_path, base)).clipboard == DEFAULT_CLIPBOARD
        text = base + '[clipboard]\ncommand = ["wl-copy"]\n'
        assert load_app_config(write(tmp_path, text)).clipboard == ("wl-copy",)
        text = base + "[clipboard]\ncommand = []\n"
        assert not load_app_config(write(tmp_path, text)).clipboard

    @pytest.mark.parametrize(
        ("command", "message"),
        [
            ('"xclip"', r"\$\.clipboard\.command: 'xclip' is not of type 'array'"),
            ('["xclip", ""]', r"\$\.clipboard\.command\[1\]: '' should be non-empty"),
            ('["xclip", 3]', r"\$\.clipboard\.command\[1\]: 3 is not of type"),
        ],
    )
    def test_clipboard_errors(self, tmp_path: Path, command: str, message: str) -> None:
        """A clipboard command must be a list of non-empty words."""
        text = (
            f'[map_data]\nroot = "r"\ndataset = "x"\n[clipboard]\ncommand = {command}\n'
        )
        with pytest.raises(ValueError, match=message):
            load_app_config(write(tmp_path, text))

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
            ("title = 'x'\n", r"\$: .*'title' was unexpected"),
            ('[map_data]\ndataset = "x"\n', r"\$\.map_data: 'root' is a required"),
            ('[map_data]\nroot = "r"\ndataset = ""\n', "should be non-empty"),
            ('[map_data]\nroot = "r"\ndataset = 3\n', "3 is not of type 'string'"),
            ('[map_data]\nroot = "r"\ndataset = "a/b"\n', "'a/b' is not a plain name"),
            (
                'ursina = 3\n[map_data]\nroot = "r"\ndataset = "x"\n',
                r"\$\.ursina: 3 is not of type 'object'",
            ),
            (
                '[map_data]\nroot = "r"\ndataset = "x"\n[i18n]\nlanguage = "../en"\n',
                r"\$\.i18n\.language: '\.\./en' is not a plain name",
            ),
            (
                '[map_data]\nroot = "r"\ndataset = "x"\n[ursina]\nasset_folder = ""\n',
                r"\$\.ursina\.asset_folder: '' should be non-empty",
            ),
            (
                '[map_data]\nroot = "r"\ndataset = "x"\ncolour = 1\n',
                r"\$\.map_data: .*'colour' was unexpected",
            ),
        ],
    )
    def test_errors(self, tmp_path: Path, text: str, message: str) -> None:
        """Bad settings raise ValueError naming the field."""
        with pytest.raises(ValueError, match=message):
            load_app_config(write(tmp_path, text))


class TestConfiguredDataset:
    """The test bed, loaded through app.toml and grid.toml."""

    def test_testbed(self) -> None:
        """The test bed loads with 144 hexes and all its layers."""
        dataset = load_configured_dataset(dataset="testbed")
        assert dataset.spec == GridSpec("L0", 40.0)
        assert set(dataset.layers) == {
            "surface",
            "landform",
            "water_fraction",
            "elevation_m",
            "polity",
            "claims",
            "districts",
        }
        surface = layer_on_day(dataset.layers["surface"], 0)
        assert len(surface) == 144
        assert set(surface.values()) == {"land", "water", "mixed"}

    def test_drained_marsh(self) -> None:
        """The marsh is basin until day 500, then plains."""
        landform = load_configured_dataset(dataset="testbed").layers["landform"]
        assert layer_on_day(landform, 499)[MARSH] == "basin"
        assert layer_on_day(landform, 500)[MARSH] == "plains"

    @pytest.mark.parametrize(
        ("tile", "day", "land", "region", "province"),
        [
            (
                KAHILAQOR,
                999,
                "land.saskantinon",
                "region.kahila_lands",
                "province.kahilaqor",
            ),
            (
                KAHILAQOR,
                1000,
                "land.saskantinon",
                "region.fatunik_dominion",
                "province.kahilaqor",
            ),
            (EAST_KOMIKOL, 0, "land.komikol", None, "province.east_komikols"),
            (KRUNKINOTTO, 0, None, None, None),
            (MOUNTAIN, 0, None, None, None),
        ],
    )
    def test_polity_known_answers(
        self,
        tile: HexCoord,
        day: int,
        land: str | None,
        region: str | None,
        province: str | None,
    ) -> None:
        """DD-005 known answers; None stands for ()."""
        dataset = load_configured_dataset(dataset="testbed")
        for level, want in ((LAND, land), (REGION, region), (PROVINCE, province)):
            expected = () if want is None else (want,)
            assert polity_at(dataset, tile, level, day) == expected

    def test_sea_has_no_polity(self) -> None:
        """Sea tiles have no polity record."""
        dataset = load_configured_dataset(dataset="testbed")
        assert polity_at(dataset, SEA, LAND, 0) is None

    def test_claims_and_districts(self) -> None:
        """Kahila claims Kahilaqor from day 1000; one tile is in both districts."""
        dataset = load_configured_dataset(dataset="testbed")
        claims = dataset.layers["claims"]
        assert KAHILAQOR not in layer_on_day(claims, 999)
        assert layer_on_day(claims, 1000)[KAHILAQOR] == ("region.kahila_lands",)
        assert districts_at(dataset, DISTRICT_OVERLAP, 0) == (
            "district.test_cultural",
            "district.test_hinterland",
        )

    def test_renamed_province(self) -> None:
        """The test Fatunik province is renamed on day 500."""
        entry = load_configured_dataset(dataset="testbed").polities.polities[
            "province.test_fatunik"
        ]
        assert name_on_day(entry, 499) == "province.test_fatunik.name"
        assert name_on_day(entry, 500) == "province.test_fatunik.later_name"

    def test_configured_map(self) -> None:
        """Registry, dataset and glossary load together."""
        world = load_configured_map(dataset="testbed")
        assert world.glossary.text("landform.hills") == "Hills"
        assert world.app.dataset == "testbed"
        assert world.app.dataset_path.name == "testbed"
        assert world.layer_order == (
            "elevation_m",
            "water_fraction",
            "surface",
            "landform",
            "polity",
            "claims",
            "districts",
        )
        assert world.dataset.layers.keys() == set(world.layer_order)

    def test_glossary_covers_testbed(self) -> None:
        """Every label the test bed shows has English text."""
        world = load_configured_map(dataset="testbed")
        texts = world.glossary.texts
        for name, definition in world.registry.layers.items():
            assert f"layer.{name}.name" in texts
            assert f"category.{definition.category}" in texts
            for value in definition.values:
                assert f"{name}.{value}" in texts
        entries: tuple[Polity | District, ...] = (
            *world.dataset.polities.polities.values(),
            *world.dataset.districts.values(),
        )
        for entry in entries:
            for record in entry.names:
                assert record.name in texts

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


def test_scratch() -> None:
    """It covers the reference image, about 2,100 tiles, imported (DD-012),
    with polities on the land tiles (DD-018), regions within their lands
    (DD-019)."""
    world = load_configured_map()
    dataset = world.dataset
    image = dataset.underlay_image
    assert image is not None
    covered = image_extent(image)
    assert dataset.extent.min_x_km <= covered.min_x_km
    assert dataset.extent.max_y_km >= covered.max_y_km
    tiles = list(hexes_in_extent(dataset.spec, dataset.extent))
    assert 2000 < len(tiles) < 2200
    assert world.layer_order == ("water_fraction", "surface", "polity")
    for name in ("water_fraction", "surface"):
        layer = dataset.layers[name]
        imported = {tile for record in layer.records for tile in record.tiles}
        assert len(imported) == len(tiles)
    polity = dataset.layers["polity"]
    held = {tile for record in polity.records for tile in record.tiles}
    assert 1700 < len(held) < len(tiles)
    regions = {
        record.value for record in polity.records if record.source.endswith("regions")
    }
    assert "region.komikols_islands" in regions
    settings = load_display_settings(world.registry, dataset.layers)
    assert settings.view.layer == "water_fraction"
