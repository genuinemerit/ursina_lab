"""
Collecting tiles to paste as a tile list (DD-015 D9–D15).

Shift+click toggles a tile; Shift+drag paints, adding or removing as the
first tile decided. Nothing here imports Ursina.
"""

from dataclasses import dataclass, replace

from saskan_grid.domain.models.glossary import Glossary
from saskan_grid.domain.models.hex_coord import HexCoord


@dataclass(frozen=True, slots=True)
class TileCollection:
    """
    The collected tiles.

    Attributes:
        tiles: The tiles collected.
        copied: Whether the tiles were copied since they last changed (D12).
        adding: While painting, True to add and False to remove; None when
            no Shift gesture is under way.
    """

    tiles: frozenset[HexCoord] = frozenset()
    copied: bool = False
    adding: bool | None = None

    def begin(self, tile: HexCoord | None) -> "TileCollection":
        """
        Start a Shift gesture on a tile (D9): toggle it, and paint the same
        way for the rest of the drag. Off the tiles, the drag adds.
        """
        adding = tile is None or tile not in self.tiles
        return replace(self, adding=adding).paint(tile)

    def paint(self, tile: HexCoord | None) -> "TileCollection":
        """Add or remove the tile as the gesture began; nothing between gestures."""
        if tile is None or self.adding is None:
            return self
        if self.adding == (tile in self.tiles):
            return self
        changed = self.tiles | {tile} if self.adding else self.tiles - {tile}
        return replace(self, tiles=changed, copied=False)

    def end(self) -> "TileCollection":
        """End the gesture."""
        return replace(self, adding=None)

    def cleared(self) -> "TileCollection":
        """Return an empty collection (D15)."""
        return TileCollection()

    def marked_copied(self) -> "TileCollection":
        """Return the collection marked as copied."""
        return replace(self, copied=True)

    def ordered(self) -> tuple[HexCoord, ...]:
        """The tiles by q, then r: the order they are written in (D13)."""
        return tuple(sorted(self.tiles, key=lambda tile: (tile.q, tile.r)))


def collected_note(glossary: Glossary, collection: TileCollection) -> str:
    """Return the HUD's collection text, e.g. "12 collected", or "" if empty."""
    if not collection.tiles:
        return ""
    tag = "ui.hud.collected_copied" if collection.copied else "ui.hud.collected"
    return glossary.text(tag, count=len(collection.tiles))
