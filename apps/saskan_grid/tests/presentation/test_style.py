"""Tests for display settings values."""

import pytest

from saskan_grid.domain.models import WorldPoint
from saskan_grid.presentation.style import (
    Action,
    BorderSettings,
    CameraSettings,
    ClaimStyle,
    CollectSettings,
    DisplaySettings,
    InspectorSettings,
    KeySettings,
    LayerStyle,
    LevelSettings,
    LineStyle,
    MeasureSettings,
    Palette,
    SelectionStyle,
    ViewSettings,
    parse_color,
)

LINE = LineStyle((0.0, 0.0, 0.0, 1.0), 1.0)


class TestParseColor:
    """Colours written as #rrggbb or #rrggbbaa."""

    def test_rgb(self) -> None:
        """Alpha defaults to 1."""
        assert parse_color("#ff8000") == (1.0, 128 / 255, 0.0, 1.0)

    def test_rgba(self) -> None:
        """Alpha is the fourth byte."""
        assert parse_color("#00000000") == (0.0, 0.0, 0.0, 0.0)

    @pytest.mark.parametrize("text", ["ff8000", "#ff80", "#ff8000ff00", "red"])
    def test_bad_form(self, text: str) -> None:
        """Other forms are rejected."""
        with pytest.raises(ValueError, match="must be '#rrggbb'"):
            parse_color(text)

    def test_bad_digit(self) -> None:
        """Only hex digits."""
        with pytest.raises(ValueError, match="non-hex digit"):
            parse_color("#gg0000")


# One distinct key per action.
BINDINGS = {action: f"key_{index}" for index, action in enumerate(Action)}


class TestKeySettings:
    """Bindings by action."""

    def test_lookup(self) -> None:
        """Keys by action, actions by key; the mapping is frozen."""
        keys = KeySettings(BINDINGS)
        assert keys[Action.QUIT] == BINDINGS[Action.QUIT]
        assert keys.action(BINDINGS[Action.TOGGLE_HELP]) is Action.TOGGLE_HELP
        assert keys.action("nothing") is None
        with pytest.raises(TypeError):
            keys.bindings[Action.QUIT] = "x"  # type: ignore[index]

    def test_missing(self) -> None:
        """Every action needs a key."""
        bindings = dict(BINDINGS)
        del bindings[Action.TILT_UP]
        with pytest.raises(ValueError, match="no key for tilt_up"):
            KeySettings(bindings)

    def test_shared(self) -> None:
        """No two actions share a key."""
        bindings = dict(BINDINGS) | {Action.QUIT: BINDINGS[Action.NEXT_LAYER]}
        with pytest.raises(ValueError, match="next_layer and quit share the key"):
            KeySettings(bindings)


def test_style_default_and_frozen() -> None:
    """Unknown layers get an empty style; mappings cannot change."""
    settings = DisplaySettings(
        ViewSettings("landform", 0, 100, 12, 1.1),
        KeySettings(BINDINGS),
        Palette((0, 0, 0, 1), (0, 0, 0, 1), (0.5, 0.5, 0.5, 1), 1.0),
        BorderSettings(LINE, LINE, LINE, LINE, 0.5, ClaimStyle(LINE, 6.0)),
        SelectionStyle(LINE, (1, 1, 1, 0.2), LINE),
        InspectorSettings(0.6, 0.8, WorldPoint(-987.6, 740.7)),
        CameraSettings(1.2, 8.0, 60.0, 2.0, 60.0, 0.8, 60.0, 180.0),
        LevelSettings(0.35, LINE, 3.0, 5.0),
        MeasureSettings(6.0, LINE, LINE, 0.01, 0.9),
        CollectSettings((1, 0.5, 0, 0.25), LINE),
        {"landform": LayerStyle({"hills": (1, 0, 0, 1)})},
    )
    assert settings.style("surface") == LayerStyle()
    with pytest.raises(TypeError):
        settings.styles["x"] = LayerStyle()  # type: ignore[index]
    with pytest.raises(TypeError):
        settings.style("landform").colors["x"] = (0, 0, 0, 1)  # type: ignore[index]
