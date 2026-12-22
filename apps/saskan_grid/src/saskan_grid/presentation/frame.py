"""
One frame of the view: tile colours and HUD text for a layer on a day, and
the border overlay for a day (DD-006, DD-007).

The controller asks for a frame after every key press and for an overlay when
the day changes. Nothing here imports Ursina.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from saskan_grid.domain.models.hex_coord import HexCoord
from saskan_grid.domain.models.places import Edge
from saskan_grid.domain.models.polity import PolityLevel
from saskan_grid.domain.models.time import Day
from saskan_grid.domain.services.borders import borders_on_day, claimed_on_day
from saskan_grid.domain.services.timeline import layer_on_day
from saskan_grid.presentation.coloring import Colorer
from saskan_grid.presentation.hud_content import HudContent, HudWriter
from saskan_grid.presentation.inspector_content import InspectorWriter
from saskan_grid.presentation.scene import MeshData, edge_mesh, hatch_mesh
from saskan_grid.presentation.style import DisplaySettings, LineStyle, Rgba
from saskan_grid.presentation.view_state import ViewState


@dataclass(frozen=True, slots=True)
class Frame:
    """Tile colours, in tile order, and the HUD text."""

    colors: tuple[Rgba, ...]
    hud: HudContent


@dataclass(frozen=True, slots=True)
class LineGroup:
    """
    One line mesh of the overlay.

    Attributes:
        name: What it draws, e.g. "land", "region_loose", "claims".
        mesh: Line segments.
        color: Line colour, opacity already applied.
        thickness: Width in pixels.
    """

    name: str
    mesh: MeshData
    color: Rgba
    thickness: float


# Draw order, bottom to top: hatching under borders, heavier borders on top.
_BORDER_ORDER = (
    PolityLevel.PROVINCE,
    PolityLevel.REGION,
    PolityLevel.ZONE,
    PolityLevel.LAND,
)


@dataclass(frozen=True, slots=True)
class FrameBuilder:
    """
    Builds frames for one dataset's tiles.

    Attributes:
        writer: HUD text writer; it holds the dataset and glossary.
        tiles: The tiles drawn, in mesh order.
        settings: Display settings.
        inspector: Inspector panel writer for the selected tile (DD-008).
    """

    writer: HudWriter
    tiles: tuple[HexCoord, ...]
    settings: DisplaySettings
    inspector: InspectorWriter

    def build(self, state: ViewState, note: str = "") -> Frame:
        """
        Return the colours and HUD text for the state's layer and day; the
        note ends the HUD subtitle.
        """
        layer = self.writer.dataset.layers[state.layer]
        values = layer_on_day(layer, state.day)
        colorer = Colorer(layer.definition, values, self.settings.style(state.layer))
        no_data = self.settings.palette.no_data
        colors = [
            None if value is None else colorer.value_color(value)
            for value in (values.get(tile) for tile in self.tiles)
        ]
        missing = any(color is None for color in colors)
        hud = self.writer.content(
            colorer,
            state.day,
            no_data if missing else None,
            state.tile_opacity,
            note,
        )
        return Frame(
            tuple(
                _faded(no_data if color is None else color, state.tile_opacity)
                for color in colors
            ),
            hud,
        )

    def overlay(self, day: Day) -> tuple[LineGroup, ...]:
        """
        Return the border overlay for the day, in draw order: hatching, then
        province, region, zone and land borders, loose before firm at each level.

        Groups with nothing to draw are left out.
        """
        dataset = self.writer.dataset
        groups: list[LineGroup] = []
        claimed = claimed_on_day(dataset, self.tiles, day)
        if claimed:
            claims = self.settings.borders.claims
            mesh = hatch_mesh(dataset.spec, claimed, claims.spacing_km)
            groups.append(_group("claims", mesh, claims.line))
        borders = borders_on_day(dataset, self.tiles, day)
        for level in _BORDER_ORDER:
            for loose in (True, False):
                edges = sorted(
                    (
                        edge
                        for edge, border in borders.items()
                        if border.level is level and border.loose is loose
                    ),
                    key=_edge_key,
                )
                if edges:
                    groups.append(self._border_group(level, loose, edges))
        return tuple(groups)

    def _border_group(
        self, level: PolityLevel, loose: bool, edges: list[Edge]
    ) -> LineGroup:
        settings = self.settings.borders
        style = {
            PolityLevel.LAND: settings.land,
            PolityLevel.REGION: settings.region,
            PolityLevel.PROVINCE: settings.province,
            PolityLevel.ZONE: settings.zone,
        }[level]
        mesh = edge_mesh(self.writer.dataset.spec, edges, style.dash)
        if loose:
            return _group(f"{level}_loose", mesh, style, settings.loose_alpha)
        return _group(str(level), mesh, style)


def context_colors(
    colors: Sequence[Rgba],
    tiles: Sequence[HexCoord],
    parent: HexCoord,
    opacity: float,
) -> tuple[Rgba, ...]:
    """
    Return whole-map tile colours faded to frame a patch (DD-014 D6).

    Every tile keeps its colour at ``opacity`` times its alpha; the parent
    tile, which the patch covers, becomes fully transparent.
    """
    return tuple(
        _faded(color, 0.0 if tile == parent else opacity)
        for color, tile in zip(colors, tiles, strict=True)
    )


def _faded(color: Rgba, opacity: float) -> Rgba:
    red, green, blue, alpha = color
    return (red, green, blue, alpha * opacity)


def _edge_key(edge: Edge) -> tuple[int, int, int]:
    """A stable order for edges, so meshes are the same on every run."""
    return (edge.tile.q, edge.tile.r, int(edge.direction))


def _group(
    name: str, mesh: MeshData, style: LineStyle, alpha: float = 1.0
) -> LineGroup:
    red, green, blue, opacity = style.color
    return LineGroup(name, mesh, (red, green, blue, opacity * alpha), style.thickness)
