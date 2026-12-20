"""Tests for the saskan-check-data command (DD-013 D6, D7)."""

import shutil
from pathlib import Path

import pytest

from saskan_grid.infrastructure.config.app_config import APP_DIR
from saskan_grid.infrastructure.run_check_data import check, dataset_names, main

MAP_DATA = APP_DIR / "map_data"


@pytest.fixture(name="app_toml")
def fixture_app_toml(tmp_path: Path) -> Path:
    """An app.toml over a copy of the registry, glossary and test bed."""
    root = tmp_path / "map_data"
    root.mkdir()
    shutil.copy(MAP_DATA / "registry.toml", root)
    shutil.copytree(MAP_DATA / "glossary", root / "glossary")
    shutil.copytree(MAP_DATA / "testbed", root / "testbed")
    (root / "references").symlink_to(MAP_DATA / "references")
    (root / "notes").mkdir()  # a folder without dataset.toml is not a dataset
    path = tmp_path / "app.toml"
    path.write_text(f'[map_data]\nroot = "{root}"\ndataset = "testbed"\n', "utf-8")
    return path


def test_dataset_names(app_toml: Path) -> None:
    """Only folders with a dataset.toml count."""
    assert dataset_names(app_toml.parent / "map_data") == ("testbed",)


def test_all_pass(app_toml: Path) -> None:
    """Every dataset loads: OK and a summary."""
    text, passed = check(app_toml)
    assert passed
    assert text.startswith("testbed: OK\n  level L0, 144 tiles")


def test_one_broken(app_toml: Path) -> None:
    """A broken dataset reports its error; the others are still checked."""
    root = app_toml.parent / "map_data"
    shutil.copytree(root / "testbed", root / "broken")
    landform = root / "broken" / "layers" / "landform.toml"
    landform.write_text(
        landform.read_text("utf-8").replace('"desert"', '"swamp"'), "utf-8"
    )
    text, passed = check(app_toml)
    assert not passed
    first, second = text.split("\n\n")
    assert first.startswith("broken: ERROR\n  ")
    assert "landform.toml" in first and "swamp" in first
    assert second.startswith("testbed: OK")
    text, passed = check(app_toml, "testbed")
    assert passed and "broken" not in text


def test_unknown_dataset(app_toml: Path) -> None:
    """A name that is not a dataset folder is an error."""
    text, passed = check(app_toml, "nowhere")
    assert not passed
    assert text.startswith("nowhere: ERROR\n  no dataset.toml in ")


def test_no_datasets(app_toml: Path) -> None:
    """A map data root without datasets is an error."""
    shutil.rmtree(app_toml.parent / "map_data" / "testbed")
    text, passed = check(app_toml)
    assert not passed
    assert text.startswith("no dataset folders")


def test_bad_settings(app_toml: Path) -> None:
    """A broken glossary stops the check before any dataset."""
    (app_toml.parent / "map_data" / "glossary" / "en.toml").write_text("x = ", "utf-8")
    text, passed = check(app_toml)
    assert not passed
    assert text.startswith("settings: ERROR\n  ")


def test_main(capsys: pytest.CaptureFixture[str]) -> None:
    """The real datasets all pass; one can be chosen; failures exit 1."""
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "scratch: OK" in out and "testbed: OK" in out
    assert main(["--dataset", "testbed"]) == 0
    assert "scratch" not in capsys.readouterr().out
    assert main(["--dataset", "nowhere"]) == 1
    assert "nowhere: ERROR" in capsys.readouterr().err
