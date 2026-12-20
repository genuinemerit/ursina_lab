"""
Display text by i18n tag (ADR-005 §5, DD-006).

Map data stores tags such as ``landform.hills``; a glossary gives each tag its
text in one language. A tag with no entry is shown as the tag itself, so a
missing translation never blocks new data.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from saskan_grid.domain.models.tag import tag


@dataclass(frozen=True, slots=True)
class Glossary:
    """
    Display text for one language, by tag.

    Texts may contain ``{name}`` fields, filled in by :meth:`text`.

    Raises:
        ValueError: If a key is not a tag.
    """

    texts: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Check the keys and freeze the mapping."""
        for key in self.texts:
            tag(key)
        object.__setattr__(self, "texts", MappingProxyType(dict(self.texts)))

    def text(self, key: str, **fields: object) -> str:
        """
        Return the text for a tag, with fields filled in.

        A missing tag returns the tag itself. A text whose fields cannot be
        filled is returned as written.

        Example:
            >>> Glossary({"ui.hud.day": "Day {day}"}).text("ui.hud.day", day=5)
            'Day 5'
            >>> Glossary().text("landform.hills")
            'landform.hills'
        """
        template = self.texts.get(key)
        if template is None:
            return key
        try:
            return template.format_map(fields)
        except (KeyError, ValueError, IndexError, AttributeError):
            return template
