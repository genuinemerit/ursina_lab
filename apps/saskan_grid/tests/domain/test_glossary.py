"""Tests for the glossary: tag lookup, fallback and fields."""

import pytest

from saskan_grid.domain.models import Glossary


class TestGlossary:
    """Display text by tag."""

    GLOSSARY = Glossary(
        {
            "landform.hills": "Hills",
            "ui.hud.day": "Day {day}",
            "ui.broken": "Open {brace",
        }
    )

    def test_lookup(self) -> None:
        """A known tag gives its text."""
        assert self.GLOSSARY.text("landform.hills") == "Hills"

    def test_missing(self) -> None:
        """A missing tag gives the tag itself."""
        assert self.GLOSSARY.text("landform.mesa") == "landform.mesa"

    def test_fields(self) -> None:
        """Fields are filled in."""
        assert self.GLOSSARY.text("ui.hud.day", day=1000) == "Day 1000"

    @pytest.mark.parametrize("key", ["ui.hud.day", "ui.broken"])
    def test_unfillable(self, key: str) -> None:
        """A text whose fields cannot be filled is returned as written."""
        assert self.GLOSSARY.text(key) == self.GLOSSARY.texts[key]

    def test_bad_key(self) -> None:
        """Keys are tags."""
        with pytest.raises(ValueError, match="not a tag"):
            Glossary({"hills": "Hills"})

    def test_frozen(self) -> None:
        """The mapping cannot be changed."""
        with pytest.raises(TypeError):
            self.GLOSSARY.texts["a.b"] = "x"  # type: ignore[index]
