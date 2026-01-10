# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Ursina Lab is a Python monorepo for Ursina 3D engine experiments. The primary app is **Hex Inspector** - a hexagonal tile grid inspector for exploring hex-based game mechanics.

## Commands

```bash
# Install dependencies
poetry install

# Run the hex inspector app
poetry run hex-inspector

# Run all tests
poetry run pytest

# Run tests with coverage
poetry run pytest --cov=apps --cov=shared
```

## Architecture

### Monorepo Structure

- `apps/` - Individual applications (currently: hex_inspector)
- `shared/` - Shared utilities across all apps
- `docs/` - Lab-wide documentation and ADRs

### Layered Architecture (per app)

Each app follows strict layer separation (see ADR-002):

1. **Domain Layer** (`domain/`) - Pure Python business logic, hex math, models
2. **Data Layer** (`data/`) - DTOs, JSON schemas, translator functions, repositories
3. **Presentation Layer** (`presentation/`) - Ursina entities, controllers, camera
4. **Infrastructure** (`infra/`) - Config, persistence

Translation pattern: `Domain Model → DTO → JSON` with explicit translator functions (`to_dto()`, `from_dto()`)

### Hex Coordinate System

Uses **cube coordinates** (x, y, z) where x + y + z = 0 (see ADR-001). This enables:

- Simple distance calculation: `(|x1-x2| + |y1-y2| + |z1-z2|) / 2`
- Trivial neighbor finding via axis movements
- Clean rotation/reflection transforms

Reference: https://www.redblobgames.com/grids/hexagons/

## Key Dependencies

- `ursina` - 3D rendering engine
- `jsonschema` - DTO validation
- `pytest` - Testing

## Conventions

- No Makefile - use Poetry scripts only
- Domain models have no knowledge of DTOs or JSON
- DTOs are validated against JSON schemas
- Presentation layer consumes domain models, not DTOs
