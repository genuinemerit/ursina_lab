# Development Roadmap (PR Sequence)

"PR-NNN" labels stages of work, documented in `pr-NNN-*.md`. They are not GitHub pull requests.

Design references: ADR-005 (map data model), ADR-006 (multi-scale grids), ADR-007 (import tooling), ADR-008 (people and polities), and the amendments to ADR-003 and ADR-004.

## PR-001: Project Scaffolding — done

Poetry setup with Ursina dependency
Directory structure
Initial README with project vision
First ADRs (001-004)

## PR-002: Domain Layer - Hex Math — done

Cube coordinate system implementation
Hex math utilities (distance, neighbors, range)
Unit tests for hex calculations
Reference implementation from Red Blob Games

## PR-003: Grid Geometry — Directions, Edges, Corners, World Layout — done

Rename `Direction` to flat-top names N, NE, SE, S, SW, NW (ADR-003 amendment)
Edge and corner addressing with single ownership (ADR-005 §3)
`GridSpec` and hex ↔ km conversion; point-in-hex lookup (ADR-006 §1, §7)
L0 extent: current map plus about 120 km margin; hex size and extent configured in `grid.toml`
Tests for ownership rules and layout round trips

## PR-004: Property Registry, Layers & Catalogs

TOML property registry with JSON Schema checking (ADR-004 amendment)
Domain models: layer, catalog entry, membership link, network segment, i18n tags
Polity catalog (sphere / region / province) and `province` layer (ADR-008)
Time validity (`valid_from` / `valid_to`, integer days) and "map on day N"
12x12 test-bed data in TOML
Repository for loading registry and map data

## PR-005: Basic Ursina Window & Grid Rendering

Render the L0 grid from domain layout (km → Ursina x/z)
Colour tiles by a chosen layer; elevation as height (optional)
Camera setup (top-down view)

## PR-006: Tile Selection & Inspection

Mouse picking
Highlight selected tile (glowing border + raise)
Overlay showing the tile's layer values for the current day

## PR-007: Camera Controls

Rotate around grid center
Zoom in/out
Pan camera

## PR-008: Reference Underlay & Land/Water Import

Inkarnate map as an aligned underlay with adjustable transparency (ADR-007)
Land/water importer producing `surface` and `water_fraction` at L0
Import report and source provenance

## PR-009: Polish & Documentation

User documentation
Code cleanup
Performance review

## Later

Elevation control points with inverse-distance fill (ADR-007)
Population rules, settlement patterns and population groups, land and marine (ADR-008)
Migration routes (ADR-008)
River and road networks, drawn as smoothed seeded curves (ADR-005 §4)
Multi-scale levels L1–L3 (ADR-006)
