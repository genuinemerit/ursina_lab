"""
What the map shows: one layer on one day, at one tile opacity (DD-006 D7,
DD-010 D6).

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
        opacity_steps: Tile opacities to cycle through, each from 0 to 1.
        opacity_index: Position of the current opacity in opacity_steps.

    Raises:
        ValueError: If layers or opacity_steps is empty, an index is out of
            range, day_step is not positive, or an opacity is outside [0, 1].
    """

    layers: tuple[str, ...]
    index: int
    day: Day
    day_step: int
    opacity_steps: tuple[float, ...] = (1.0,)
    opacity_index: int = 0

    def __post_init__(self) -> None:
        """Check the fields."""
        if not self.layers:
            raise ValueError("there are no layers to show")
        if not 0 <= self.index < len(self.layers):
            raise ValueError(f"layer index {self.index} is out of range")
        if self.day_step <= 0:
            raise ValueError(f"day_step must be positive, got {self.day_step}")
        if not self.opacity_steps:
            raise ValueError("there are no tile opacity steps")
        if not all(0.0 <= step <= 1.0 for step in self.opacity_steps):
            raise ValueError(f"tile opacities must be in [0, 1]: {self.opacity_steps}")
        if not 0 <= self.opacity_index < len(self.opacity_steps):
            raise ValueError(f"opacity index {self.opacity_index} is out of range")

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

    @property
    def tile_opacity(self) -> float:
        """The current tile opacity, from 0 to 1."""
        return self.opacity_steps[self.opacity_index]

    def with_tile_opacities(self, steps: Sequence[float]) -> "ViewState":
        """Return the state cycling through these opacities, at the first."""
        return replace(self, opacity_steps=tuple(steps), opacity_index=0)

    def next_tile_opacity(self) -> "ViewState":
        """Step to the next tile opacity, wrapping to the first."""
        return replace(
            self, opacity_index=(self.opacity_index + 1) % len(self.opacity_steps)
        )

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
