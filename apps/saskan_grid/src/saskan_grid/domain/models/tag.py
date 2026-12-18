"""
I18n tags (ADR-005 §5).

Map data never stores display text. Text fields hold tags: lowercase ASCII
segments joined by dots, such as ``settlement.byenung.name``. Enum values are
single segments and double as tag suffixes (``landform.hills``).
"""

import re
from typing import NewType

Tag = NewType("Tag", str)

SEGMENT_PATTERN = r"[a-z][a-z0-9_]*"
_SEGMENT = re.compile(SEGMENT_PATTERN)
_TAG = re.compile(rf"{SEGMENT_PATTERN}(?:\.{SEGMENT_PATTERN})+")


def is_tag_segment(text: object) -> bool:
    """Return True if text is one tag segment, e.g. ``hills``."""
    return isinstance(text, str) and _SEGMENT.fullmatch(text) is not None


def tag(text: object) -> Tag:
    """
    Return text as a Tag after checking its format.

    A tag is two or more segments joined by dots; each segment starts with a
    lowercase letter followed by lowercase letters, digits or underscores.

    Raises:
        ValueError: If text is not a valid tag.

    Example:
        >>> tag("landform.hills")
        'landform.hills'
    """
    if not isinstance(text, str) or _TAG.fullmatch(text) is None:
        raise ValueError(
            f"{text!r} is not a tag: use lowercase segments joined by dots, "
            "e.g. 'settlement.byenung.name'"
        )
    return Tag(text)
