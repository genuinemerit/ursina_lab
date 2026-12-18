# Saskan Grid Documentation

For what Saskan Grid is and how its grid is designed, see the [project README](../README.md).

## Status

- Done: cube-coordinate hex math (DD-002); grid geometry: flat-top directions, edge and corner addresses, hex ↔ km layout, grid size and extent in `grid.toml` (DD-003)
- In design: property registry, layers and time (DD-004)
- The app opens a window with a placeholder message; grid rendering arrives in DD-006

## Contents

- [Roadmap](roadmap.md) - The sequence of detailed designs (DDs)
- [Detailed designs](dd/) - One document per DD: plan, decisions, outcome
- [Architecture decision records](adr/) - Design decisions, listed below
- [References](references/) - Saskan map (image and labelled PDF), technical links, tooling notes
- [User guide](user/) - Coming later

## Architecture decision records

- [ADR-001](adr/adr-001-use-cube-coords.md) - Cube coordinates for the hex grid
- [ADR-002](adr/adr-002-separation-of-layers.md) - Layer separation with DTOs (amended: domain models follow ADR-005)
- [ADR-003](adr/adr-003-use-flat-top-hex.md) - Flat-top hex orientation (amended: orientation belongs to the domain)
- [ADR-004](adr/adr-004-jsonschema_dtos.md) - jsonschema with dataclasses (amended: TOML registry first)
- [ADR-005](adr/adr-005-map-data-model.md) - Map data model: layers, catalogs, places, time
- [ADR-006](adr/adr-006-multi-scale-grids.md) - Multi-scale grids
- [ADR-007](adr/adr-007-import-tooling.md) - Import tooling for external map sources
- [ADR-008](adr/adr-008-people-and-polities.md) - People and polities on the map

## Working on the code

Code is in `apps/saskan_grid/`, in four layers: `domain/` (hex math, layout, map models), `data/` (schemas, repositories), `presentation/` (Ursina) and `infrastructure/` (TOML config). Run the app with `poetry run saskan-grid`; commands for tests and linters are in [CLAUDE.md](../CLAUDE.md).
