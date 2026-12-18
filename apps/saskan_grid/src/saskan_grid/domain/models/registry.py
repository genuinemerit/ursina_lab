"""
The property registry: what each layer holds (ADR-005 §1, §2, §7).

A layer is one property over one grid level. Its definition gives the kind of
value, the unit for numbers, the allowed values for enums, and how values
combine across zoom levels. Only ``num`` and ``enum`` kinds exist so far;
``ref`` and ``refs`` arrive with the polity catalog (DD-005).
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType

from saskan_grid.domain.models.tag import is_tag_segment

LayerValue = float | str


class ValueKind(StrEnum):
    """How a layer value is written."""

    NUM = "num"
    ENUM = "enum"


class Category(StrEnum):
    """Broad grouping of layers (ADR-005, initial properties)."""

    GEOGRAPHIC = "geographic"
    POLITICAL = "political"
    PEOPLE = "people"
    TRANSPORT = "transport"


class Unit(StrEnum):
    """Real units for numeric layers (ADR-005 §2)."""

    M = "m"
    KM = "km"
    KM2 = "km2"
    PEOPLE = "people"
    PEOPLE_PER_KM2 = "people_per_km2"
    KM_PER_DAY = "km_per_day"
    FRACTION = "fraction"


class Aggregate(StrEnum):
    """How child values combine into a parent value (ADR-005 §2)."""

    SUM = "sum"
    MEAN = "mean"
    MODE = "mode"


_AGGREGATES: dict[ValueKind, tuple[Aggregate, ...]] = {
    ValueKind.NUM: (Aggregate.SUM, Aggregate.MEAN),
    ValueKind.ENUM: (Aggregate.MODE,),
}


@dataclass(frozen=True, slots=True)
class LayerDef:
    """
    Definition of one layer.

    Attributes:
        name: Layer name, a tag segment such as ``elevation_m``.
        category: Broad grouping.
        kind: NUM or ENUM.
        aggregate: How values combine across levels; allowed values depend
            on the kind.
        unit: Required for NUM, absent for ENUM.
        value_range: Optional inclusive (min, max) for NUM.
        values: Allowed values for ENUM, each a tag segment.

    Raises:
        ValueError: If the definition is inconsistent with its kind.
    """

    name: str
    category: Category
    kind: ValueKind
    aggregate: Aggregate
    unit: Unit | None = None
    value_range: tuple[float, float] | None = None
    values: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Check the definition against its kind."""
        if not is_tag_segment(self.name):
            raise ValueError(f"layer name {self.name!r} is not a tag segment")
        if self.aggregate not in _AGGREGATES[self.kind]:
            allowed = ", ".join(_AGGREGATES[self.kind])
            raise ValueError(
                f"layer {self.name}: aggregate for {self.kind} must be one of "
                f"{allowed}, got {self.aggregate}"
            )
        if self.kind is ValueKind.NUM:
            self._check_num()
        else:
            self._check_enum()

    def _check_num(self) -> None:
        if self.unit is None:
            raise ValueError(f"layer {self.name}: a num layer needs a unit")
        if self.values:
            raise ValueError(f"layer {self.name}: a num layer has no values list")
        if self.value_range is not None:
            low, high = self.value_range
            if not (math.isfinite(low) and math.isfinite(high)) or low > high:
                raise ValueError(
                    f"layer {self.name}: range must be finite with min <= max, "
                    f"got {self.value_range}"
                )

    def _check_enum(self) -> None:
        if self.unit is not None or self.value_range is not None:
            raise ValueError(f"layer {self.name}: an enum layer has no unit or range")
        if not self.values:
            raise ValueError(f"layer {self.name}: an enum layer needs values")
        if len(set(self.values)) != len(self.values):
            raise ValueError(f"layer {self.name}: enum values must be unique")
        for value in self.values:
            if not is_tag_segment(value):
                raise ValueError(
                    f"layer {self.name}: enum value {value!r} is not a tag segment"
                )

    def check_value(self, value: object) -> LayerValue:
        """
        Return value in canonical form if it is valid for this layer.

        NUM values are returned as float; ENUM values as str.

        Raises:
            ValueError: If the value has the wrong type, lies outside the
                range, or is not an allowed enum value.
        """
        if self.kind is ValueKind.NUM:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(
                    f"layer {self.name}: value must be a number, got {value!r}"
                )
            number = float(value)
            if not math.isfinite(number):
                raise ValueError(f"layer {self.name}: value must be finite")
            if self.value_range is not None:
                low, high = self.value_range
                if not low <= number <= high:
                    raise ValueError(
                        f"layer {self.name}: value {value} is outside "
                        f"[{low}, {high}] {self.unit}"
                    )
            return number
        if not isinstance(value, str) or value not in self.values:
            allowed = ", ".join(self.values)
            raise ValueError(
                f"layer {self.name}: value must be one of {allowed}, got {value!r}"
            )
        return value


@dataclass(frozen=True, slots=True)
class Registry:
    """
    All layer definitions, by name.

    Raises:
        ValueError: If a key does not match its definition's name.
    """

    layers: Mapping[str, LayerDef] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Check keys and freeze the mapping."""
        for name, definition in self.layers.items():
            if name != definition.name:
                raise ValueError(
                    f"registry key {name!r} does not match layer {definition.name!r}"
                )
        object.__setattr__(self, "layers", MappingProxyType(dict(self.layers)))
