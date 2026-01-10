# Development Roadmap (PR Sequence)

## PR-001: Project Scaffolding

Poetry setup with Ursina dependency
Directory structure
Initial README with project vision
First ADRs (001-004)

## PR-002: Domain Layer - Hex Math

Cube coordinate system implementation
Hex math utilities (distance, neighbors, conversion functions)
Unit tests for hex calculations
Reference implementation from Red Blob Games

## PR-003: Domain Models & Schemas

Tile model (coordinates, properties)
HexGrid model (collection of tiles)
JSONSchema definitions for DTOs
Repository pattern setup

## PR-004: Basic Ursina Window & Grid Rendering

Simple Ursina app initialization
Render 12x12 flat-top hex grid
Camera setup (top-down view)
No interaction yet - just visualization

## PR-005: Tile Selection & Highlight

Mouse picking/raycasting
Highlight selected tile (glowing border + raise)
Display coordinates in UI overlay

## PR-006: Camera Controls

Rotate around grid center
Zoom in/out
Pan camera (optional)

## PR-007: Polish & Documentation

User documentation
Code cleanup
Performance review
