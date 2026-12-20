"""Tests for loading a glossary from TOML."""

from pathlib import Path

import pytest

from saskan_grid.data.repositories import load_glossary

GLOSSARY = """
[ui]
hud.day = "Day {day}"

[landform]
hills = "Hills"

[province.kahilaqor]
name = "Kahilaqor"
"""


def write(tmp_path: Path, text: str) -> Path:
    """Write a glossary file and return its path."""
    path = tmp_path / "en.toml"
    path.write_text(text, encoding="utf-8")
    return path


class TestLoadGlossary:
    """Flattening and checking glossary files."""

    def test_flattens(self, tmp_path: Path) -> None:
        """Tables and dotted keys become tags."""
        glossary = load_glossary(write(tmp_path, GLOSSARY))
        assert dict(glossary.texts) == {
            "ui.hud.day": "Day {day}",
            "landform.hills": "Hills",
            "province.kahilaqor.name": "Kahilaqor",
        }

    @pytest.mark.parametrize(
        "text",
        [
            'title = "Saskan"\n',
            '[landform]\nHills = "Hills"\n',
            "[landform]\nhills = 3\n",
            '[landform]\nhills = ""\n',
            "[landform]\n",
        ],
    )
    def test_schema_errors(self, tmp_path: Path, text: str) -> None:
        """Top-level texts, bad segments, non-strings and empty tables fail."""
        with pytest.raises(ValueError, match=r"en\.toml: \$"):
            load_glossary(write(tmp_path, text))

    def test_text_and_table(self, tmp_path: Path) -> None:
        """A tag cannot be both a text and a table: TOML rejects it."""
        text = '[landform]\nhills = "Hills"\nhills.high = "High hills"\n'
        with pytest.raises(ValueError, match="invalid TOML"):
            load_glossary(write(tmp_path, text))
