"""Tests for help panel content (DD-009 D11, D12)."""

from dataclasses import replace

import pytest

from saskan_grid.domain.models import Glossary
from saskan_grid.infrastructure.config import load_display_settings
from saskan_grid.infrastructure.map_data import ConfiguredMap, load_configured_map
from saskan_grid.presentation.help_content import KEY_LINES, MOUSE_LINES, HelpWriter
from saskan_grid.presentation.style import Action, KeySettings


@pytest.fixture(name="world", scope="module")
def world_fixture() -> ConfiguredMap:
    """The test bed and its glossary, loaded once."""
    return load_configured_map(dataset="testbed")


def keys(world: ConfiguredMap) -> KeySettings:
    """The packaged key bindings."""
    return load_display_settings(world.registry, world.dataset.layers).keys


class TestHelp:
    """Lines, key text, rebinding and fallbacks."""

    def test_every_action_once(self) -> None:
        """Each action has exactly one place in the panel."""
        listed = [action for actions, _ in KEY_LINES for action in actions]
        assert sorted(listed) == sorted(Action)

    def test_packaged(self, world: ConfiguredMap) -> None:
        """English key names and labels; mouse lines last."""
        content = HelpWriter(world.glossary).content(keys(world))
        assert content.title == "Keys"
        lines = {line.action: line.keys for line in content.lines}
        assert lines["Next / previous layer"] == "Tab / Shift+Tab"
        assert lines["Day forward / back"] == "] / ["
        assert lines["Descend into tile / ascend"] == "PgDn / PgUp"
        assert lines["Copy / clear collected tiles"] == "C / Shift+C"
        assert content.lines[3].keys == "Up / Down / Left / Right"
        assert lines["Quit"] == "Ctrl+W"
        assert lines["Zoom in / out"] == "= / -"
        assert [line.keys for line in content.lines[-len(MOUSE_LINES) :]] == [
            "Left click",
            "Left drag",
            "Shift+click / drag",
            "Right drag",
            "Middle drag",
            "Wheel",
        ]
        assert content.hint == "H: keys"

    def test_rebinding(self, world: ConfiguredMap) -> None:
        """A new binding shows; a name with no glossary text shows as written."""
        bindings = dict(keys(world).bindings) | {Action.TOGGLE_HELP: "f1"}
        content = HelpWriter(world.glossary).content(KeySettings(bindings))
        assert content.hint == "f1: keys"

    def test_empty_glossary(self, world: ConfiguredMap) -> None:
        """With no glossary, labels are tags and keys show as written."""
        writer = HelpWriter(Glossary())
        content = writer.content(keys(world))
        assert content.title == "ui.help.title"
        assert content.lines[0].keys == "tab / shift+tab"
        assert writer.key_text("control+w") == "control+w"
        assert replace(content.lines[0], keys="x").action == "ui.help.layer"
