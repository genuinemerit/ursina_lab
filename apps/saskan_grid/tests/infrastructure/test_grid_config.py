"""Tests for loading grid levels from TOML configuration."""

from pathlib import Path

import pytest

from saskan_grid.domain.models import Extent, GridSpec
from saskan_grid.domain.services import hexes_in_extent
from saskan_grid.infrastructure.config import GridLevel, level_below, load_grid_level

VALID = """
[levels.L0]
across_flats_km = 2

[levels.L0.extent]
min_x_km = -10.0
min_y_km = -5
max_x_km = 10.0
max_y_km = 5.0
"""


def write(tmp_path: Path, text: str) -> Path:
    """Write a config file and return its path."""
    path = tmp_path / "grid.toml"
    path.write_text(text, encoding="utf-8")
    return path


class TestPackagedConfig:
    """The grid.toml shipped with the package."""

    def test_l0(self) -> None:
        """L0 is 40 km hexes over the map plus a 120 km margin."""
        level = load_grid_level("L0")
        assert level.spec == GridSpec("L0", 40.0)
        assert level.extent == Extent(-1108.0, -861.0, 1108.0, 861.0)

    def test_l0_hex_count(self) -> None:
        """The L0 extent holds 2,741 hexes (about 64 x 43)."""
        level = load_grid_level("L0")
        assert len(hexes_in_extent(level.spec, level.extent)) == 2741

    def test_l1(self) -> None:
        """L1 is 2 km hexes, 20 across an L0 hex, over the same extent (DD-014 D1)."""
        l0, l1 = load_grid_level("L0"), load_grid_level("L1")
        assert l1.spec == GridSpec("L1", 2.0)
        assert l1.extent == l0.extent
        assert l0.spec.across_flats_km / l1.spec.across_flats_km == 20

    def test_unknown_level(self) -> None:
        """Levels not in the file are reported."""
        with pytest.raises(ValueError, match=r"packaged.*no \[levels\.L9\] table"):
            load_grid_level("L9")


class TestLevelBelow:
    """The next finer level, in file order (DD-014 D1)."""

    def test_packaged(self) -> None:
        """L1 is below L0."""
        assert level_below("L0") == "L1"

    @pytest.mark.parametrize(
        ("level", "message"),
        [("L9", r"no \[levels\.L9\] table"), ("L0", "no level below L0")],
    )
    def test_errors(self, tmp_path: Path, level: str, message: str) -> None:
        """An unknown level, or the finest one, has nothing below it."""
        with pytest.raises(ValueError, match=message):
            level_below(level, write(tmp_path, VALID))


class TestCustomFile:
    """Loading from an explicit path."""

    def test_valid_file(self, tmp_path: Path) -> None:
        """Size and extent come from the given file; ints are accepted."""
        level = load_grid_level("L0", write(tmp_path, VALID))
        assert level == GridLevel(GridSpec("L0", 2.0), Extent(-10.0, -5.0, 10.0, 5.0))

    def test_missing_file(self, tmp_path: Path) -> None:
        """A missing file is a ValueError naming the file."""
        with pytest.raises(ValueError, match="cannot read"):
            load_grid_level("L0", tmp_path / "absent.toml")

    def test_invalid_toml(self, tmp_path: Path) -> None:
        """A syntax error is reported."""
        with pytest.raises(ValueError, match="invalid TOML"):
            load_grid_level("L0", write(tmp_path, "[levels.L0\n"))

    def test_no_levels_table(self, tmp_path: Path) -> None:
        """A file without [levels] is refused by the schema."""
        with pytest.raises(ValueError, match=r"\$: .*'title' was unexpected"):
            load_grid_level("L0", write(tmp_path, "title = 'x'\n"))

    def test_missing_size(self, tmp_path: Path) -> None:
        """across_flats_km is required."""
        text = VALID.replace("across_flats_km = 2\n", "")
        with pytest.raises(
            ValueError, match=r"\$\.levels\.L0: 'across_flats_km' is a required"
        ):
            load_grid_level("L0", write(tmp_path, text))

    def test_missing_extent(self, tmp_path: Path) -> None:
        """The extent table is required."""
        text = "[levels.L0]\nacross_flats_km = 2\n"
        with pytest.raises(ValueError, match=r"\$\.levels\.L0: 'extent' is a required"):
            load_grid_level("L0", write(tmp_path, text))

    def test_missing_extent_field(self, tmp_path: Path) -> None:
        """Each extent bound is required."""
        text = VALID.replace("max_y_km = 5.0\n", "")
        with pytest.raises(
            ValueError, match=r"\$\.levels\.L0\.extent: 'max_y_km' is a required"
        ):
            load_grid_level("L0", write(tmp_path, text))

    @pytest.mark.parametrize("value", ['"40"', "true"])
    def test_non_numeric(self, tmp_path: Path, value: str) -> None:
        """Strings and booleans are not numbers."""
        text = VALID.replace("across_flats_km = 2", f"across_flats_km = {value}")
        with pytest.raises(
            ValueError, match=r"across_flats_km: .* is not of type 'number'"
        ):
            load_grid_level("L0", write(tmp_path, text))

    def test_non_positive_size(self, tmp_path: Path) -> None:
        """A size of zero is refused by the schema."""
        text = VALID.replace("across_flats_km = 2", "across_flats_km = 0")
        with pytest.raises(
            ValueError, match=r"grid\.toml: .*across_flats_km: 0 is less"
        ):
            load_grid_level("L0", write(tmp_path, text))

    def test_min_above_max(self, tmp_path: Path) -> None:
        """An inverted extent is reported."""
        text = VALID.replace("min_x_km = -10.0", "min_x_km = 11.0")
        with pytest.raises(ValueError, match="min_x_km .* exceeds max_x_km"):
            load_grid_level("L0", write(tmp_path, text))
