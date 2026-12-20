"""
A dataset: one map's catalogs and layers over one grid level and extent.

Checks that span files (a layer's level, tiles inside the extent, known
sources) are made by the loader, which can name the file at fault.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from saskan_grid.domain.models.catalog import ImageAlignment, Source
from saskan_grid.domain.models.district import District
from saskan_grid.domain.models.grid import Extent, GridSpec
from saskan_grid.domain.models.layer import Layer
from saskan_grid.domain.models.polity import PolityCatalog


@dataclass(frozen=True, slots=True)
class Dataset:
    """
    A loaded map.

    Attributes:
        spec: The grid level the dataset uses.
        extent: Rectangle of hexes the dataset covers.
        sources: Source catalog, by id.
        layers: Layers, by name.
        polities: Polity catalog and memberships; empty if the dataset has
            none.
        districts: District catalog, by id; empty if the dataset has none.
        notes: Free-text author notes; never displayed.
        underlay: Id of the image source drawn under the map (DD-010 D3).

    Raises:
        ValueError: If a key does not match its entry, or the underlay is
            not a source with an image.
    """

    spec: GridSpec
    extent: Extent
    sources: Mapping[str, Source]
    layers: Mapping[str, Layer]
    polities: PolityCatalog = field(default_factory=PolityCatalog)
    districts: Mapping[str, District] = field(default_factory=dict)
    notes: str = ""
    underlay: str | None = None

    def __post_init__(self) -> None:
        """Check keys and the underlay; freeze the mappings."""
        for key, source in self.sources.items():
            if key != source.id:
                raise ValueError(f"source key {key!r} does not match {source.id!r}")
        for key, layer in self.layers.items():
            if key != layer.definition.name:
                raise ValueError(
                    f"layer key {key!r} does not match {layer.definition.name!r}"
                )
        for key, district in self.districts.items():
            if key != district.id:
                raise ValueError(f"district key {key!r} does not match {district.id!r}")
        if self.underlay is not None:
            image_source = self.sources.get(self.underlay)
            if image_source is None:
                raise ValueError(f"underlay {self.underlay!r} is not a source")
            if image_source.image is None:
                raise ValueError(f"underlay {self.underlay!r} has no image")
        object.__setattr__(self, "sources", MappingProxyType(dict(self.sources)))
        object.__setattr__(self, "layers", MappingProxyType(dict(self.layers)))
        object.__setattr__(self, "districts", MappingProxyType(dict(self.districts)))

    @property
    def underlay_image(self) -> ImageAlignment | None:
        """Return the underlay's image alignment, if the dataset has one."""
        if self.underlay is None:
            return None
        return self.sources[self.underlay].image
