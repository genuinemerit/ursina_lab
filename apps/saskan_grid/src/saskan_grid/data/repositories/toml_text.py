"""
Writing map data as readable TOML text (DD-012 D6, DD-015 D13).

Tile lists are written the same way everywhere: ``[q, r]`` pairs, eight to
a line, as in the hand-written files.
"""

from collections.abc import Sequence

from saskan_grid.domain.models.hex_coord import HexCoord

TILES_PER_LINE = 8


def tile_lines(tiles: Sequence[HexCoord]) -> list[str]:
    """
    Return a ``tiles = [...]`` array as lines, in the order given.

    Example:
        >>> print("\\n".join(tile_lines([HexCoord(0, 0, 0), HexCoord(2, -1, -1)])))
        tiles = [
            [0, 0], [2, -1],
        ]
    """
    pairs = [f"[{tile.q}, {tile.r}]" for tile in tiles]
    lines = ["tiles = ["]
    for start in range(0, len(pairs), TILES_PER_LINE):
        lines.append("    " + ", ".join(pairs[start : start + TILES_PER_LINE]) + ",")
    lines.append("]")
    return lines
