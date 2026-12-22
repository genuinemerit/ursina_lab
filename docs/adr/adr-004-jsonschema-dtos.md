# ADR-004: Use jsonschema with Dataclasses and Translator Functions for DTOs

Status: Approved 10-Jan-2026

Context:
Need a serialization strategy for DTOs that:

Validates data contracts
Remains lightweight
Gives explicit control over domain↔DTO mapping
Doesn't couple domain models to serialization libraries
Provides structure and type hints for better IDE support

Options considered:

Pydantic: Auto-validation, type hints, popular, but adds coupling
dataclasses + jsonschema: Standard library + validation, explicit
Plain dicts + jsonschema: Maximum control, but lacks structure

Decision:

Use Python dataclasses for DTOs with jsonschema for validation and explicit translator functions.
Rationale:

Structure with simplicity: Dataclasses provide type hints and structure without external dependencies
Explicit boundaries: Translator functions make conversion visible in code
Standards-based: JSON Schema is a specification, portable to other languages
No coupling: Domain models have zero knowledge of serialization
IDE support: Type hints enable autocomplete and static analysis
Documentation: JSON schemas double as API documentation
Standard library: Dataclasses are built-in (Python 3.7+)

Trade-offs Accepted:

More manual code (write translators by hand)
No automatic validation on assignment (vs Pydantic)
Runtime validation only via jsonschema

We value: Explicit control and clarity over convenience, with enough structure for maintainability

Implementation Pattern:

```python

from dataclasses import dataclass, asdict
import jsonschema

# DTO definition with type hints
@dataclass
class TileDTO:
    x: int
    y: int
    z: int
    properties: dict

# JSON Schema for validation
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

# Translator: Domain → DTO
def to_dto(tile: Tile) -> TileDTO:
    return TileDTO(
        x=tile.x,
        y=tile.y,
        z=tile.z,
        properties=tile.properties.copy()
    )

# Translator: DTO → Domain (with validation)
def from_dto(dto: TileDTO) -> Tile:
    # Validate against schema
    jsonschema.validate(asdict(dto), TILE_SCHEMA)
    
    tile = Tile(dto.x, dto.y, dto.z)
    tile.properties = dto.properties.copy()
    return tile

# Serialization to/from JSON
def to_json(dto: TileDTO) -> dict:
    return asdict(dto)

def from_json(data: dict) -> TileDTO:
    jsonschema.validate(data, TILE_SCHEMA)
    return TileDTO(**data)
```

Consequences:

Positive: Type hints improve IDE experience (VS Code autocomplete)
Positive: Dataclasses are Pythonic and widely understood
Positive: Complete control over serialization logic
Positive: Easy to debug (explicit conversions)
Positive: Schemas are human-readable documentation
Negative: Must write tests for every translator function
Negative: Potential for schema/dataclass drift
Mitigation: CI tests that validate roundtrip conversion and schema compliance

Tools:

IDE: VS Code (with Python and JSON Schema extensions)
Database: DBeaver (for future SQLite inspection)
Testing: pytest with schema validation tests

## Amendment (17-Dec-2026): Registry first, DTOs when needed

**Context:** The shape of tile data is still being designed (ADR-005), and nothing is saved or sent over a network yet. Defining full DTOs now would mean changing dataclasses, schemas and translators together on every design change.

**Decision:**

- **Now**: properties are declared in a hand-written **TOML registry**, read with `tomllib` (standard library) and checked with **JSON Schema** via `jsonschema`. A `#:schema` comment gives editor validation and autocomplete in VS Code (Even Better TOML). The schema lives in `data/schemas/`.
- **Map data files** (layer values, catalogs) for the test bed are also TOML, checked the same way.
- **Deferred**: dataclass DTOs and translator functions, as described above, are introduced when persistence or a network boundary needs them. The pattern in this ADR still applies at that point.
- TOML is not expected to scale to full-size data. When it stops being practical, storage moves to SQLite or compact JSON behind the repository interface. That change needs its own ADR.
- The `TileDTO` example above illustrates the pattern only. Tiles have no `properties` dict; data is held in layers and catalogs (ADR-005, ADR-002 amendment), and future DTOs will follow that shape.
