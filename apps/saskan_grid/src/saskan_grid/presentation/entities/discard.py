"""
Remove Ursina entities for good.

Hiding an entity, or unhooking it from its parent, leaves it in Ursina's
``scene.entities`` list, which is walked every frame. Only ``destroy`` takes
it out, and ``destroy`` does not reach an entity's children, so they are
destroyed first.
"""

from collections.abc import Iterable

from ursina import Entity, destroy


def discard(entities: Iterable[Entity]) -> None:
    """Destroy the entities and everything under them."""
    for entity in list(entities):
        discard(entity.children)
        destroy(entity)
