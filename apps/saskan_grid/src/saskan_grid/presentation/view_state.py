"""
What the map shows: one layer on one day (DD-006 D7).

Each step returns a new state; layers wrap around at either end. Nothing here
imports Ursina.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace

from saskan_grid.domain.models.time import Day


@dataclass(frozen=True, slots=True)
class ViewState:
    """
    The layer and day shown.

    Attributes:
        layers: Layer names to cycle through, in order.
        index: Position of the shown layer in layers.
        day: Day shown.
        day_step: Days per step.

    Raises:
        ValueError: If layers is empty, index is out of range, or day_step
            is not positive.
    """

    layers: tuple[str, ...]
    index: int
    day: Day
    day_step: int

    def __post_init__(self) -> None:
        """Check the fields."""
        if not self.layers:
            raise ValueError("there are no layers to show")
        if not 0 <= self.index < len(self.layers):
            raise ValueError(f"layer index {self.index} is out of range")
        if self.day_step <= 0:
            raise ValueError(f"day_step must be positive, got {self.day_step}")

    @classmethod
    def start(
        cls, layers: Sequence[str], layer: str, day: Day, day_step: int
    ) -> "ViewState":
        """
        Return the state showing the named layer.

        Raises:
            ValueError: If the layer is not among layers.
        """
        if layer not in layers:
            raise ValueError(
                f"layer {layer!r} is not in the dataset; "
                f"choose one of {', '.join(layers)}"
            )
        return cls(tuple(layers), list(layers).index(layer), day, day_step)

    @property
    def layer(self) -> str:
        """The layer shown."""
        return self.layers[self.index]

    def next_layer(self) -> "ViewState":
        """Show the next layer, wrapping to the first."""
        return replace(self, index=(self.index + 1) % len(self.layers))

    def previous_layer(self) -> "ViewState":
        """Show the previous layer, wrapping to the last."""
        return replace(self, index=(self.index - 1) % len(self.layers))

    def day_forward(self) -> "ViewState":
        """Show day + day_step."""
        return replace(self, day=self.day + self.day_step)

    def day_back(self) -> "ViewState":
        """Show day - day_step."""
        return replace(self, day=self.day - self.day_step)
