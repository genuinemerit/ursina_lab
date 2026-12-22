# DD-002: Domain Layer - Hex Math

**Status:** Done — Jan-2026 (approved 10-Jan-2026)
**Type:** Feature - Domain Layer
**Branch:** `develop`

> **Historical note (22-Dec-2026):** this DD was written before the current DD format. The work is done; the checklists are kept as written, not ticked. Later DDs renamed the cube fields to `q, r, s` and fixed flat-top direction names (DD-003). Where this document and the code differ, `CLAUDE.md` and the later DDs are current.

---

## Overview

Implement the foundational hexagonal grid mathematics using cube coordinates. This DD creates the core domain logic that all future hex-based features will depend on.

Pure domain layer work - no UI, no persistence, no DTOs. Just clean, well-tested mathematical operations.

---

## Scope

**Included:**

- `HexCoord` class with cube coordinates (x, y, z)
- Coordinate validation and invariant enforcement
- Distance calculations
- Neighbor finding (all 6 directions with Direction enum)
- Common hex math utilities (arithmetic via service functions)
- Module exports for clean imports
- Comprehensive unit test suite
- Documentation with mathematical formulas

**Excluded:**

- Grid/collection management (future DD)
- Tile properties (future DD)
- DTO layer (future DD)
- Any Ursina/rendering code

---

## Tasks Checklist

### 1. Core HexCoord Class

**File:** `apps/saskan_grid/src/saskan_grid/domain/models/hex_coord.py`

- [ ] Implement `HexCoord` class with cube coordinates

```python
  class HexCoord:
      """
      Hexagonal coordinate using cube coordinate system.
      Invariant: x + y + z = 0
      """
      def __init__(self, x: int, y: int, z: int):
          # Validate invariant
          # Store coordinates
```

- [ ] Coordinate validation in constructor
- [ ] Implement `__eq__` for equality comparison
- [ ] Implement `__hash__` for use in sets/dicts
- [ ] Implement `__repr__` for debugging
- [ ] Add type hints throughout

### 2. Hex Math Service

**File:** `apps/saskan_grid/src/saskan_grid/domain/services/hex_math.py`

- [ ] **Distance calculation**

```python
  def distance(a: HexCoord, b: HexCoord) -> int:
      """
      Manhattan distance in cube coordinates.
      Formula: (|x1-x2| + |y1-y2| + |z1-z2|) / 2
      """
  ```

- [ ] **Direction representation (Enum + vectors)**

```python
  from enum import IntEnum

  class Direction(IntEnum):
      """Six directions for flat-top hexagons, clockwise from East."""
      E = 0   # East
      SE = 1  # Southeast
      SW = 2  # Southwest
      W = 3   # West
      NW = 4  # Northwest
      NE = 5  # Northeast

  # Direction vectors indexed by Direction enum
  DIRECTION_VECTORS: tuple[HexCoord, ...] = (
      HexCoord(+1, -1,  0),  # E
      HexCoord(+1,  0, -1),  # SE
      HexCoord( 0, +1, -1),  # SW
      HexCoord(-1, +1,  0),  # W
      HexCoord(-1,  0, +1),  # NW
      HexCoord( 0, -1, +1),  # NE
  )
  ```

- [ ] **Neighbor finding**

```python
  def neighbor(coord: HexCoord, direction: Direction) -> HexCoord:
      """Get neighbor in given direction"""

  def all_neighbors(coord: HexCoord) -> list[HexCoord]:
      """Get all 6 neighbors (clockwise from East)"""
  ```

- [ ] **Coordinate arithmetic**

```python

  def add(a: HexCoord, b: HexCoord) -> HexCoord:
      """Add two hex coordinates"""
  
  def subtract(a: HexCoord, b: HexCoord) -> HexCoord:
      """Subtract two hex coordinates"""
  
  def scale(coord: HexCoord, factor: int) -> HexCoord:
      """Scale a coordinate by integer factor"""
  ```

- [ ] **Range/area functions** (bonus if time permits)

```python
  def in_range(center: HexCoord, radius: int) -> list[HexCoord]:
      """
      Get all coordinates within radius of center.
      Returns coordinates in spiral order from center outward,
      each ring clockwise starting from East.
      """
  ```

**Note:** All arithmetic operations (`add`, `subtract`, `scale`) are service functions,
not operators on `HexCoord`. This keeps `HexCoord` as a simple immutable data container.

### 3. Comprehensive Unit Tests

**File:** `apps/saskan_grid/tests/domain/test_hex_coord.py`

- [ ] **Coordinate creation and validation**
  - [ ] Valid coordinates (x+y+z=0)
  - [ ] Invalid coordinates raise ValueError
  - [ ] Edge case: (0, 0, 0)

- [ ] **Equality and hashing**
  - [ ] Equal coordinates compare equal
  - [ ] Different coordinates compare unequal
  - [ ] Hash consistency for use in sets/dicts

- [ ] **String representation**
  - [ ] `repr()` shows all three coordinates clearly

**File:** `apps/saskan_grid/tests/domain/test_hex_math.py`

- [ ] **Distance calculations**
  - [ ] Distance from coord to itself = 0
  - [ ] Distance is symmetric: d(a,b) = d(b,a)
  - [ ] Known distances: (0,0,0) to (3,-1,-2) = 3
  - [ ] Negative coordinates work correctly

- [ ] **Neighbor finding**
  - [ ] All 6 neighbors from (0,0,0) are correct
  - [ ] Direction enum values (Direction.E, Direction.SE, etc.) work
  - [ ] Invalid direction raises error
  - [ ] Opposite directions: neighbor(neighbor(c, E), W) == c

- [ ] **Coordinate arithmetic**
  - [ ] Addition preserves invariant
  - [ ] Subtraction preserves invariant
  - [ ] Scaling preserves invariant
  - [ ] Identity: add(a, subtract(b, b)) = a

- [ ] **Range/area** (if implemented)
  - [ ] Range 0 returns only center
  - [ ] Range 1 returns center + 6 neighbors = 7 tiles
  - [ ] Range 2 returns 19 tiles
  - [ ] Spiral order: center first, then ring 1 (E, SE, SW, W, NW, NE), then ring 2, etc.

### 4. Documentation

- [ ] Add docstrings to all public functions with:
  - Purpose/description
  - Mathematical formula (where applicable)
  - Parameters and return types
  - Example usage
- [ ] Reference Red Blob Games in module docstring
- [ ] Add inline comments for non-obvious math

### 5. Module Exports

Update `__init__.py` files for cleaner imports:

**File:** `apps/saskan_grid/src/saskan_grid/domain/models/__init__.py`

```python
from saskan_grid.domain.models.hex_coord import HexCoord

__all__ = ["HexCoord"]
```

**File:** `apps/saskan_grid/src/saskan_grid/domain/services/__init__.py`

```python
from saskan_grid.domain.services.hex_math import (
    Direction,
    DIRECTION_VECTORS,
    distance,
    neighbor,
    all_neighbors,
    add,
    subtract,
    scale,
    # in_range,  # uncomment if implemented
)

__all__ = [
    "Direction",
    "DIRECTION_VECTORS",
    "distance",
    "neighbor",
    "all_neighbors",
    "add",
    "subtract",
    "scale",
]
```

This enables clean imports like:

```python
from saskan_grid.domain.models import HexCoord
from saskan_grid.domain.services import distance, Direction
```

---

### Mathematical Reference

All algorithms based on: **[Red Blob Games - Hexagonal Grids](https://www.redblobgames.com/grids/hexagons/)**

**Key Formulas:**

1. **Cube Coordinate Invariant:**

``` text
   x + y + z = 0
   ```

2. **Distance:**

```text
   distance = (|x₁ - x₂| + |y₁ - y₂| + |z₁ - z₂|) / 2
   ```

3. **Direction Vectors (Flat-Top):**

```text
   E:  (+1, -1,  0)    W:  (-1, +1,  0)
   SE: (+1,  0, -1)    NW: (-1,  0, +1)
   SW: ( 0, +1, -1)    NE: ( 0, -1, +1)
   ```

4. **Neighbor:**

```text
   neighbor(coord, direction) = coord + DIRECTIONS[direction]
   ```

---

### Testing Strategy

#### Automated Tests to Extend

**Unit Tests:**

- [ ] 100% coverage target for `hex_coord.py` and `hex_math.py`
- [ ] Property-based testing with hypothesis:

```python
  from hypothesis import given
  from hypothesis.strategies import integers
  
  @given(integers(), integers())
  def test_invariant_preserved(x, y):
      z = -x - y
      coord = HexCoord(x, y, z)
      assert coord.x + coord.y + coord.z == 0
  ```

- [ ] Edge cases:
  - Origin (0, 0, 0)
  - Large coordinates (±1000)
  - Arithmetic overflow prevention
- [ ] Error handling:
  - Invalid coordinates (x+y+z ≠ 0)
  - Out-of-range direction indices

**Integration Tests:**

- Not applicable for this DD (pure domain logic)

**Performance Tests:** (optional)

- [ ] Distance calculation for 10,000 coordinate pairs < 1ms
- [ ] Neighbor generation for 1,000 coordinates < 1ms

---

### Code Review Checklist

**Reviewer Focus Areas:**

- [ ] **Mathematical correctness**: Verify formulas against Red Blob Games
- [ ] **Invariant enforcement**: x+y+z=0 maintained in all operations
- [ ] **Type safety**: All functions have complete type hints
- [ ] **Immutability**: HexCoord should be immutable (no setters)
- [ ] **Test coverage**: All public methods have tests
- [ ] **Documentation**: Clear docstrings with examples

**Linting & Quality:** (all tools in dev dependencies)

- [ ] Run `black` for formatting: `poetry run black apps/saskan_grid/src apps/saskan_grid/tests`
- [ ] Run `pylint`: `poetry run pylint apps/saskan_grid/src/saskan_grid`
- [ ] Run `mypy` for type checking: `poetry run mypy apps/saskan_grid/src`
- [ ] No magic numbers (use Direction enum and named constants)
- [ ] No commented-out code

**Human Smoke Tests:**

- [ ] Manually verify distance calculation with paper/calculator:
  - Distance from (1, -2, 1) to (3, -1, -2) should be 3
- [ ] Print all neighbors of (0, 0, 0) and verify visually:

```python
  origin = HexCoord(0, 0, 0)
  for i, n in enumerate(all_neighbors(origin)):
      print(f"Direction {i}: {n}")
```

- [ ] Verify invariant enforcement:

```python
  try:
      invalid = HexCoord(1, 1, 1)  # Should raise ValueError
  except ValueError:
      print("✓ Invariant properly enforced")
  ```

---

### Acceptance Criteria

**Must have:**

- [ ] `HexCoord` class fully implemented with validation
- [ ] Distance and neighbor functions working correctly
- [ ] All unit tests passing with >95% coverage
- [ ] All functions have type hints and docstrings
- [ ] Code follows Black formatting
- [ ] No pylint errors or warnings

**Nice to have:**

- [ ] Range/area functions implemented (with spiral ordering)
- [ ] Performance benchmarks documented

**Required tooling:** (already in dev dependencies)

- [ ] hypothesis for property-based testing
- [ ] black, pylint, mypy for code quality

---

### Implementation Notes

**For Claude Code:**

1. **Start with HexCoord class:**
   - Keep it simple and immutable
   - Consider making it a `dataclass` with `frozen=True` for immutability
   - Validate invariant in `__post_init__` if using dataclass

2. **Direction representation:**
   - Use `Direction(IntEnum)` for named directions (E, SE, SW, W, NW, NE)
   - Use `DIRECTION_VECTORS` tuple indexed by Direction enum
   - Both defined in `hex_math.py` module

3. **Test-driven approach:**
   - Write tests first for each function
   - Red → Green → Refactor

4. **Import organization:**

```python
   # domain/models/hex_coord.py
   from dataclasses import dataclass
   from typing import override  # Python 3.12+
   
   # domain/services/hex_math.py
   from saskan_grid.domain.models.hex_coord import HexCoord
   ```

5. **Example immutable HexCoord:**

```python
   from dataclasses import dataclass
   
   @dataclass(frozen=True)
   class HexCoord:
       x: int
       y: int
       z: int
       
       def __post_init__(self):
           if self.x + self.y + self.z != 0:
               raise ValueError(
                   f"Cube coordinates must satisfy x+y+z=0, "
                   f"got x={self.x}, y={self.y}, z={self.z}"
               )
   ```

---

### Git Workflow

> **Superseded (18-Dec-2026):** the project now works only on `develop`, committing and pushing directly to it, with no feature branches. The workflow below is kept as a historical record of DD-002.

```bash
# Start from develop
git checkout develop
git pull origin develop

# Create feature branch
git checkout -b feature/pr-002-hex-math

# Implement and commit iteratively
git add apps/saskan_grid/src/saskan_grid/domain/models/hex_coord.py
git commit -m "feat(domain): add HexCoord class with cube coordinates"

git add apps/saskan_grid/src/saskan_grid/domain/services/hex_math.py
git commit -m "feat(domain): add hex math utilities (distance, neighbors)"

git add apps/saskan_grid/tests/domain/
git commit -m "test(domain): add comprehensive hex math unit tests"

# Run all tests before finalizing
poetry run pytest

# Simulated PR review (self-review or with architect)
# ... review and refine ...

# Merge to develop
git checkout develop
git merge feature/pr-002-hex-math --no-ff -m "Merge PR-002: Domain Layer - Hex Math"

# Optional: Delete feature branch
git branch -d feature/pr-002-hex-math
```

---

### Post-DD Verification

After merging to `develop`:

1. Run full test suite: `poetry run pytest -v`
2. Verify coverage: `poetry run pytest --cov=saskan_grid.domain tests/domain/`
3. Smoke test in Python REPL:

```python
   from saskan_grid.domain.models.hex_coord import HexCoord
   from saskan_grid.domain.services.hex_math import distance, all_neighbors
   
   origin = HexCoord(0, 0, 0)
   target = HexCoord(3, -1, -2)
   
   print(f"Distance: {distance(origin, target)}")  # Should be 3
   print(f"Neighbors: {all_neighbors(origin)}")    # Should be 6 coords
   ```

---

### References

- **Primary:** [Red Blob Games - Hexagonal Grids](https://www.redblobgames.com/grids/hexagons/)
  - Section: Cube Coordinates
  - Section: Distances
  - Section: Neighbors
- **Python dataclasses:** [PEP 557](https://peps.python.org/pep-0557/)
- **Type hints:** [PEP 484](https://peps.python.org/pep-0484/)
