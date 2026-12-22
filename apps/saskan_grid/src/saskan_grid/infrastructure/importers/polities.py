"""
Polity areas from a lands map (DD-018 D7, ADR-007).

The lands map is the underlay with border lines and labels drawn on it, on
the same canvas. A pixel is a border line where the lands map is clearly
darker than the underlay (step 1). Lines, water and ignore boxes are barriers
(step 2). Each polity's area is flood-filled over land from its seed points,
then its seed boxes take the land no fill reached (step 3). Each tile gets
the polity holding most of its pixels (step 4). A land tile the fill could
not reach, usually one covered by a big label, takes its neighbours' polity
when at least three of them have one and all agree. The merge judge lets a
narrower import (regions) refine a broader one (lands) (DD-019 D2).
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from saskan_grid.domain.models.catalog import ImageAlignment
from saskan_grid.domain.models.grid import GridSpec
from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.polity import PolityCatalog
from saskan_grid.domain.models.registry import LayerValue
from saskan_grid.domain.services.hex_math import all_neighbors
from saskan_grid.domain.services.politics import within
from saskan_grid.infrastructure.importers.land_water import Judge, Outcome
from saskan_grid.infrastructure.importers.pixels import (
    counted,
    hex_corners,
    hex_window,
    value_counts,
)
from saskan_grid.infrastructure.importers.settings import LineSettings, Seed

OPEN = 0
BARRIER = 255
MAX_SEEDS = 254  # labels 1-254 in an "L" image
MIN_AGREEING = 3  # neighbours that must agree to fill an unreached tile
_ON = 255


def line_mask(
    lands: Image.Image, underlay: Image.Image, settings: LineSettings
) -> Image.Image:
    """Return 255 where the lands map has a border line (or label), else 0."""
    lands_l = lands.convert("L")
    darker = ImageChops.subtract(underlay.convert("L"), lands_l)
    mask = ImageChops.multiply(
        darker.point(lambda level: _ON if level >= settings.darker_by else 0),
        lands_l.point(lambda level: _ON if level <= settings.value_max else 0),
    )
    if settings.close_px > 1:
        mask = mask.filter(ImageFilter.MaxFilter(settings.close_px))
    return mask


def barriers(
    lines: Image.Image,
    water: Image.Image,
    keep: Image.Image | None,
    size: tuple[int, int],
    edge_px: int = 0,
) -> Image.Image:
    """
    Return the barriers at the working size: 255 where any line pixel falls,
    where most pixels are water, where pixels are ignored, and in a frame
    edge_px deep (in working pixels) round the image.
    """
    line_part = lines.resize(size, Image.Resampling.BOX).point(
        lambda level: _ON if level > 0 else 0
    )
    water_part = water.resize(size, Image.Resampling.BOX).point(
        lambda level: _ON if level >= 128 else 0
    )
    combined = ImageChops.lighter(line_part, water_part)
    if keep is not None:
        combined = ImageChops.lighter(combined, ImageChops.invert(keep))
    if edge_px > 0:
        width, height = size
        ImageDraw.Draw(combined).rectangle(
            (0, 0, width - 1, height - 1), outline=_ON, width=edge_px
        )
    return combined


@dataclass(frozen=True, slots=True)
class Fill:
    """
    The filled areas at the working scale.

    Attributes:
        labels: 0 where no polity, else 1 + the seed's index.
        unreached: 255 on land (not a barrier) that no seed reached.
    """

    labels: Image.Image
    unreached: Image.Image


def fill(barrier: Image.Image, seeds: Sequence[Seed], scale: float) -> Fill:
    """
    Fill each seed's area over the open pixels of the barrier image.

    Raises:
        ValueError: If there are too many seeds, or a seed point or box lies
            off the image, a point lies on a barrier or in another seed's
            area.
    """
    if len(seeds) > MAX_SEEDS:
        raise ValueError(f"at most {MAX_SEEDS} seeds, got {len(seeds)}")
    grid = _Grid(
        bytearray(barrier.point(lambda level: BARRIER if level else OPEN).tobytes()),
        *barrier.size,
    )
    for label, seed in enumerate(seeds, start=1):
        for point in seed.at_px:
            grid.flood(grid.start(point, scale, seed, seeds), label)
    for label, seed in enumerate(seeds, start=1):
        for box in seed.box_px:
            grid.claim(box, scale, label, seed.polity)
    size = (grid.width, grid.height)
    unreached = bytes(_ON if cell == OPEN else 0 for cell in grid.cells)
    return Fill(
        Image.frombytes("L", size, bytes(grid.cells.translate(_NO_BARRIER))),
        Image.frombytes("L", size, unreached),
    )


_NO_BARRIER = bytes(range(255)) + b"\x00"


@dataclass(slots=True)
class _Grid:
    """The working pixels: OPEN, BARRIER or a seed's label, row by row."""

    cells: bytearray
    width: int
    height: int

    def start(
        self, point: tuple[int, int], scale: float, seed: Seed, seeds: Sequence[Seed]
    ) -> int:
        """Return a seed point's position, refusing a badly placed one."""
        x, y = point
        column, row = int(x * scale), int(y * scale)
        if not (0 <= column < self.width and 0 <= row < self.height):
            raise ValueError(f"seed {seed.polity} at {[x, y]} is off the image")
        position = row * self.width + column
        found = self.cells[position]
        if found == BARRIER:
            raise ValueError(
                f"seed {seed.polity} at {[x, y]} lies on a border line, "
                "water or an ignore box"
            )
        if found != OPEN and seeds[found - 1] is not seed:
            raise ValueError(
                f"seed {seed.polity} at {[x, y]} lies in the area already "
                f"filled for {seeds[found - 1].polity}: a border line has a gap"
            )
        return position

    def flood(self, start: int, label: int) -> None:
        """Fill the open pixels connected to start (4 neighbours), by rows."""
        cells, width = self.cells, self.width
        stack = [start]
        while stack:
            position = stack.pop()
            if cells[position] != OPEN:
                continue
            row_start = position - position % width
            left = position
            while left > row_start and cells[left - 1] == OPEN:
                left -= 1
            right = position
            while right < row_start + width - 1 and cells[right + 1] == OPEN:
                right += 1
            cells[left : right + 1] = bytes([label]) * (right + 1 - left)
            row = position // width
            for neighbour in (row - 1, row + 1):
                if 0 <= neighbour < self.height:
                    shift = (neighbour - row) * width
                    stack.extend(self._run_starts(left + shift, right + shift))

    def _run_starts(self, first: int, last: int) -> list[int]:
        """Return the first position of each run of open pixels in a span."""
        starts = []
        previous_open = False
        for position in range(first, last + 1):
            is_open = self.cells[position] == OPEN
            if is_open and not previous_open:
                starts.append(position)
            previous_open = is_open
        return starts

    def claim(
        self, box: tuple[int, int, int, int], scale: float, label: int, polity: str
    ) -> None:
        """Give the box's open pixels the label."""
        left, top, right, bottom = (round(value * scale) for value in box)
        if not (0 <= left < right <= self.width and 0 <= top < bottom <= self.height):
            raise ValueError(f"seed {polity} box {list(box)} is not inside the image")
        label_byte = bytes([label])
        for row in range(top, bottom):
            start, end = row * self.width + left, row * self.width + right
            self.cells[start:end] = bytes(self.cells[start:end]).replace(
                b"\x00", label_byte
            )


@dataclass(frozen=True, slots=True)
class TilePolity:
    """
    The polity a tile gets (step 4).

    Attributes:
        polity: The polity id with the most pixels in the tile.
        purity: Its share of the tile's labelled pixels.
    """

    polity: str
    purity: float


@dataclass(frozen=True, slots=True)
class TileResult:
    """
    What the fill gives each tile.

    Attributes:
        assigned: Tiles with a polity: by majority of their pixels, or from
            their neighbours.
        unreached: Tiles with enough land that no seed reached, too little
            labelled land, and neighbours that do not agree; no record.
        from_neighbours: Assigned tiles that took their neighbours' polity.
    """

    assigned: dict[HexCoord, TilePolity]
    unreached: tuple[HexCoord, ...]
    from_neighbours: tuple[HexCoord, ...] = ()


@dataclass(frozen=True, slots=True)
class Canvas:
    """
    Where tiles are counted on the working images.

    Attributes:
        alignment: The source image's alignment.
        spec: The grid.
        scale: The working scale.
        keep: The kept-pixels mask at the working size, or None.
    """

    alignment: ImageAlignment
    spec: GridSpec
    scale: float
    keep: Image.Image | None = None


def tile_polities(
    filled: Fill,
    polities: Sequence[str],
    canvas: Canvas,
    tiles: Iterable[HexCoord],
    min_land_share: float,
) -> TileResult:
    """
    Return each tile's polity by majority of its counted pixels.

    Args:
        filled: The fill; label n is polities[n - 1].
        polities: The polity id of each seed, in seed order.
        canvas: Where tiles are counted.
        tiles: The tiles to look at.
        min_land_share: The share of a tile's pixels that must be labelled
            (or unreached land) for it to count.
    """
    assigned: dict[HexCoord, TilePolity] = {}
    unreached: list[HexCoord] = []
    for tile in tiles:
        corners = hex_corners(canvas.alignment, canvas.spec, tile, canvas.scale)
        window = hex_window(filled.labels.size, corners, canvas.keep)
        if window is None:
            continue
        found = _majority(value_counts(filled.labels, window), polities)
        needed = min_land_share * counted(window)
        if found is not None and found[1] >= needed:
            assigned[tile] = found[0]
        elif value_counts(filled.unreached, window)[_ON] >= needed:
            unreached.append(tile)
    return from_neighbours(assigned, unreached)


def _majority(
    counts: list[int], polities: Sequence[str]
) -> tuple[TilePolity, int] | None:
    """Return the winning polity and the labelled pixel count, if any."""
    by_polity: dict[str, int] = {}
    for label, polity in enumerate(polities, start=1):
        by_polity[polity] = by_polity.get(polity, 0) + counts[label]
    labelled = sum(by_polity.values())
    if not labelled:
        return None
    best, most = max(by_polity.items(), key=lambda item: item[1])
    return TilePolity(best, most / labelled), labelled


def from_neighbours(
    assigned: dict[HexCoord, TilePolity], unreached: Sequence[HexCoord]
) -> TileResult:
    """
    Give each unreached tile its neighbours' polity, when at least
    MIN_AGREEING of them have one and all agree; repeat until nothing
    changes, so a row of label tiles fills from both ends.
    """
    result = dict(assigned)
    waiting = list(unreached)
    filled: list[HexCoord] = []
    changed = True
    while changed:
        changed = False
        for tile in list(waiting):
            around = [
                result[near].polity for near in all_neighbors(tile) if near in result
            ]
            if len(around) >= MIN_AGREEING and len(set(around)) == 1:
                result[tile] = TilePolity(around[0], 1.0)
                waiting.remove(tile)
                filled.append(tile)
                changed = True
    return TileResult(result, tuple(waiting), tuple(filled))


def polity_judge(catalog: PolityCatalog) -> Judge:
    """
    Return the merge judge for the polity layer (DD-019 D2): a held polity
    is broader when the imported one lies within it, narrower when it lies
    within the imported one. Anything else, ``"none"`` included, conflicts.
    """

    def judge(held: LayerValue, imported: LayerValue) -> Outcome:
        if held == imported:
            return Outcome.SAME
        known = catalog.polities
        if isinstance(held, str) and isinstance(imported, str):
            if held in known and imported in known:
                if within(catalog, imported, held):
                    return Outcome.BROADER
                if within(catalog, held, imported):
                    return Outcome.NARROWER
        return Outcome.CONFLICT

    return judge
