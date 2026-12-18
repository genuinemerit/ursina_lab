# ADR-002: Separate Data and Presentation Layers with DTO Pattern

Status: Approved 10-Jan-2026

Context:

This prototype is designed to evolve into a client-server architecture. Mixing domain logic with rendering code creates tight coupling and makes future refactoring painful.

We need clear boundaries between:

Domain logic (hex grid operations, tile properties)
Data transfer (serialization for future network/storage)
Presentation (Ursina rendering)

Decision:

Implement strict layer separation with explicit DTO translation:
Domain Model → DTO → JSON → [Future: Network/Storage]
              ↑
              Translator Functions
Layer Responsibilities:

Domain Layer (domain/models/)

Pure Python classes (Tile, HexGrid)
Business logic and hex math
No knowledge of DTOs or JSON

Data Layer (data/dtos/)

Data Transfer Objects (plain dicts or dataclasses)
JSON Schema definitions
Translator functions: to_dto(model) and from_dto(dto)

Presentation Layer (presentation/)

Ursina entities and controllers
Consumes domain models (not DTOs)
No serialization knowledge

Translation Pattern:

```python

# domain/models/tile.py
class Tile:
    def __init__(self, x: int, y: int, z: int):
        assert x + y + z == 0
        self.x, self.y, self.z = x, y, z
        self.properties = {}

# data/dtos/tile_dto.py
TILE_SCHEMA = {
    "type": "object",
    "properties": {
        "x": {"type": "integer"},
        "y": {"type": "integer"},
        "z": {"type": "integer"},
        "properties": {"type": "object"}
    },
    "required": ["x", "y", "z"]
}

def to_dto(tile: Tile) -> dict:
    return {
        "x": tile.x,
        "y": tile.y,
        "z": tile.z,
        "properties": tile.properties.copy()
    }

def from_dto(data: dict) -> Tile:
    jsonschema.validate(data, TILE_SCHEMA)
    tile = Tile(data["x"], data["y"], data["z"])
    tile.properties = data.get("properties", {})
    return tile
```

**Rationale:**

1. **Explicit over implicit**: Clear translator functions make data flow visible
2. **Testability**: Each layer can be tested independently
3. **Future client-server**: DTOs become the API contract
4. **No magic**: Avoids hidden serialization behavior (unlike ORM decorators)
5. **Schema validation**: jsonschema catches contract violations early

**Consequences:**

- **Positive**: Clean separation enables future architectural changes
- **Positive**: Domain models remain pure Python, easy to reason about
- **Positive**: JSON schemas serve as documentation and validation
- **Negative**: Manual translator functions (more code to write)
- **Negative**: Must keep schemas and models in sync
- **Mitigation**: Comprehensive unit tests for translators

## Amendment (18-Dec-2026): Domain models follow the map data model

**Context:** The `Tile` / `HexGrid` classes and the per-tile `properties` dict above predate the map data model (ADR-005), which replaces them. Grid layout has also moved into the domain (ADR-003 amendment, ADR-006), and DTOs are deferred (ADR-004 amendment).

**Decision:**

- The layer separation and the translation pattern above still hold. The `Tile` code is an illustration of the pattern, not a planned model.
- Domain models are `HexCoord`, `GridSpec` (hex ↔ km layout), layers, catalog entries, membership links and network segments (ADR-005, ADR-008). There is no `Tile` class with a `properties` dict: a tile's values are whatever each layer holds at its coordinate.
- The domain owns grid geometry in the world km frame; the presentation layer owns only km ↔ Ursina mapping.
- Until DTOs are needed, the data layer reads TOML registry and map files, checked by JSON Schema, and builds domain models directly (ADR-004 amendment).
