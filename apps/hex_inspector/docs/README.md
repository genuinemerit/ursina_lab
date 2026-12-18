# Hex Inspector

A 3D hexagonal tile grid inspector built with Ursina engine.

## Overview

Hex Inspector is a visualization tool for exploring hex-based game mechanics and layering mapped game data (geographic, political, demographic, cultural) over a hex grid. It is developed on a 12x12 test bed; the prototype target is the Saskan Lands map at 40 km hexes (about 64x43 including a margin).

## Status

- Done: cube-coordinate hex math (`HexCoord`, distance, neighbors, range) with tests (PR-002)
- Done: grid geometry: flat-top directions, edge and corner addresses, hex ↔ km layout, grid size and extent in `grid.toml` (PR-003)
- Currently the app opens a window with a placeholder message
- See the [roadmap](dev/overview.md) for upcoming PRs

## Planned Features

- Flat-top hexagonal grid using cube coordinates
- Map data as layers and catalogs, with history over time (PR-004)
- 3D visualization with Ursina engine (PR-005)
- Tile selection and inspection (PR-006)
- Camera controls: rotate, zoom, pan (PR-007)
- Reference underlay of the existing map and land/water import (PR-008)
- Later: elevation, rivers and roads, multi-scale zoom

## Quick Start

```bash
# From the ursina_lab root
poetry run hex-inspector
```

## Architecture

This app follows the layered architecture defined in the lab-wide ADRs:

- `src/hex_inspector/domain/` - Hex math and grid layout (`HexCoord`, `GridSpec`), layers, catalogs
- `src/hex_inspector/data/` - TOML registry and map data, JSON schemas, repositories (DTOs later)
- `src/hex_inspector/presentation/` - Ursina entities, controllers, camera
- `src/hex_inspector/infrastructure/` - Config, persistence

## Documentation

- [Development PRs](dev/) - Implementation documentation
- [User Guide](user/) - End-user documentation (coming soon)

## Key Design Decisions

- [ADR-001](../../../docs/adr/adr-001-use-cube-coords.md) - Cube coordinates for hex grid
- [ADR-002](../../../docs/adr/adr-002-separation-of-layers.md) - Layer separation with DTOs (amended: domain models follow ADR-005)
- [ADR-003](../../../docs/adr/adr-003-use-flat-top-hex.md) - Flat-top hex orientation
- [ADR-004](../../../docs/adr/adr-004-jsonschema_dtos.md) - jsonschema with dataclasses (amended: TOML registry first)
- [ADR-005](../../../docs/adr/adr-005-map-data-model.md) - Map data model: layers, catalogs, places, time
- [ADR-006](../../../docs/adr/adr-006-multi-scale-grids.md) - Multi-scale grids (design only)
- [ADR-007](../../../docs/adr/adr-007-import-tooling.md) - Import tooling for external map sources
- [ADR-008](../../../docs/adr/adr-008-people-and-polities.md) - People and polities on the map
