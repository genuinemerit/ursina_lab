"""
What the help panel says: every key and mouse command (DD-009 D11, D12).

Keys come from the bindings in ``display.toml``, so the panel is right after
any rebinding. Labels are glossary tags ``ui.help.*``; each part of a key
binding shows through ``key.<part>`` (``"shift+tab"`` → "Shift+Tab"),
falling back to the part itself. Nothing here imports Ursina.
"""

import re
from dataclasses import dataclass

from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.presentation.style import Action, KeySettings

# Actions that share a help line, in panel order; each action appears once.
KEY_LINES: tuple[tuple[tuple[Action, ...], str], ...] = (
    ((Action.NEXT_LAYER, Action.PREVIOUS_LAYER), "ui.help.layer"),
    ((Action.DAY_FORWARD, Action.DAY_BACK), "ui.help.day"),
    ((Action.DESCEND, Action.ASCEND), "ui.help.level"),
    (
        (Action.PAN_UP, Action.PAN_DOWN, Action.PAN_LEFT, Action.PAN_RIGHT),
        "ui.help.pan",
    ),
    ((Action.ZOOM_IN, Action.ZOOM_OUT), "ui.help.zoom"),
    ((Action.ROTATE_LEFT, Action.ROTATE_RIGHT), "ui.help.rotate"),
    ((Action.TILT_UP, Action.TILT_DOWN), "ui.help.tilt"),
    ((Action.RESET_VIEW,), "ui.help.reset_view"),
    ((Action.CYCLE_TILE_OPACITY,), "ui.help.cycle_tile_opacity"),
    ((Action.TOGGLE_BORDERS,), "ui.help.toggle_borders"),
    ((Action.CLEAR_SELECTION,), "ui.help.clear_selection"),
    ((Action.COPY_COLLECTED, Action.CLEAR_COLLECTED), "ui.help.collected"),
    ((Action.TOGGLE_HELP,), "ui.help.toggle_help"),
    ((Action.QUIT,), "ui.help.quit"),
)

# Fixed mouse commands: (key text tag, label tag).
MOUSE_LINES: tuple[tuple[str, str], ...] = (
    ("key.left_click", "ui.help.mouse_select"),
    ("key.left_drag", "ui.help.mouse_measure"),
    ("key.shift_click_drag", "ui.help.mouse_collect"),
    ("key.right_drag", "ui.help.mouse_pan"),
    ("key.middle_drag", "ui.help.mouse_rotate"),
    ("key.wheel", "ui.help.mouse_zoom"),
)

KEY_SEPARATOR = " / "
_PART = re.compile(r"[a-z][a-z0-9_]*")


@dataclass(frozen=True, slots=True)
class HelpLine:
    """One command: the keys to press and what they do."""

    keys: str
    action: str


@dataclass(frozen=True, slots=True)
class HelpContent:
    """The panel's title and lines, and the hint shown while it is hidden."""

    title: str
    lines: tuple[HelpLine, ...]
    hint: str


@dataclass(frozen=True, slots=True)
class HelpWriter:
    """Writes help content from key bindings and a glossary."""

    glossary: Glossary

    def content(self, keys: KeySettings) -> HelpContent:
        """Return the help panel content for the bindings."""
        text = self.glossary.text
        lines = [
            HelpLine(
                KEY_SEPARATOR.join(self.key_text(keys[action]) for action in actions),
                text(label),
            )
            for actions, label in KEY_LINES
        ]
        lines.extend(
            HelpLine(text(keys_tag), text(label)) for keys_tag, label in MOUSE_LINES
        )
        return HelpContent(
            title=text("ui.help.title"),
            lines=tuple(lines),
            hint=text("ui.help.hint", toggle=self.key_text(keys[Action.TOGGLE_HELP])),
        )

    def key_text(self, binding: str) -> str:
        """
        Return a key binding as shown, e.g. ``"control+w"`` as "Ctrl+W".

        Each part reads ``key.<part>`` (spaces as underscores) from the
        glossary, or shows as itself if there is no such text.
        """
        return "+".join(self._part(part) for part in binding.split("+"))

    def _part(self, part: str) -> str:
        name = part.replace(" ", "_")
        tag = f"key.{name}"
        if _PART.fullmatch(name) and tag in self.glossary.texts:
            return self.glossary.text(tag)
        return part
