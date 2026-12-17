# Hex Inspector

A 3D hexagonal tile grid inspector built with Ursina engine.

## Overview

Hex Inspector is a visualization tool for exploring hex-based game mechanics. It will render a 12x12 flat-top hexagonal grid and allow inspection of individual tiles.

## Status

- Done: cube-coordinate hex math (`HexCoord`, distance, neighbors, range) with tests (PR-002)
- Currently the app opens a window with a placeholder message
- See the [roadmap](dev/overview.md) for upcoming PRs

## Planned Features

- Flat-top hexagonal grid using cube coordinates
- 3D visualization with Ursina engine (PR-004)
- Tile selection and highlighting (PR-005)
- Camera controls: rotate, zoom, pan (PR-006)

## Quick Start

```bash
# From the ursina_lab root
poetry run hex-inspector
```

## Architecture

This app follows the layered architecture defined in the lab-wide ADRs:

- `src/hex_inspector/domain/` - Hex math, models (Tile, HexGrid)
- `src/hex_inspector/data/` - DTOs, JSON schemas, repositories
- `src/hex_inspector/presentation/` - Ursina entities, controllers, camera
- `src/hex_inspector/infrastructure/` - Config, persistence

## Documentation

- [Development PRs](dev/) - Implementation documentation
- [User Guide](user/) - End-user documentation (coming soon)

## Key Design Decisions

- [ADR-001](../../../docs/adr/adr-001-use-cube-coords.md) - Cube coordinates for hex grid
- [ADR-002](../../../docs/adr/adr-002-separation-of-layers.md) - Layer separation with DTOs
- [ADR-003](../../../docs/adr/adr-003-use-flat-top-hex.md) - Flat-top hex orientation
- [ADR-004](../../../docs/adr/adr-004-jsonschema_dtos.md) - jsonschema with dataclasses
