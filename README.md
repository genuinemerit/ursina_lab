# Ursina Lab

An experimental laboratory for Ursina engine projects, prototypes, and explorations. This monorepo houses multiple applications built with shared architectural patterns and utilities.

## Philosophy

This lab emphasizes:
- **Clean Architecture**: Proper separation of concerns across all apps
- **Shared Learning**: Common patterns and utilities benefit all projects
- **Rapid Prototyping**: Quick iteration on game mechanics and visualizations
- **Production Mindset**: Even prototypes follow good engineering practices

## Applications

### Hex Inspector (v0.1.0 - Active)
A 3D hexagonal tile grid inspector for exploring hex-based game mechanics.

**Status**: Initial prototype
**Features**: 12x12 flat-top hex grid, 3D visualization, tile inspection, camera controls
**Docs**: [apps/hex_inspector/docs/](apps/hex_inspector/docs/)

### Future Apps
- TBD - More Ursina experiments coming soon!

## Architecture

All apps follow a layered architecture pattern:
- **Domain Layer**: Pure business logic
- **Data Layer**: DTOs, schemas, persistence
- **Presentation Layer**: Ursina rendering and interaction
- **Infrastructure**: Cross-cutting concerns

**Shared Resources:**
- Common utilities in `shared/`
- Lab-wide ADRs in `docs/adr/`
- Consistent dependency management via Poetry

See [Architecture Decision Records](docs/adr/) for detailed design decisions.

## Getting Started

### Prerequisites
- Python 3.10 or higher
- Poetry for dependency management
- Git with SSH configured for GitHub

### Installation

```bash
# Clone the repository
git clone git@github.com:genuinemerit/ursina_lab.git
cd ursina_lab

# Install all dependencies
poetry install

# Run an application
poetry run hex-inspector
```

## Development

```bash
# Run tests for all apps
poetry run pytest

# Run tests with coverage
poetry run pytest --cov=apps --cov=shared

# Activate virtual environment
source poetry_activate
```

## Project Structure

```
ursina_lab/
├── apps/           # Individual applications
├── shared/         # Shared utilities and code
├── docs/           # Lab-wide documentation
└── pyproject.toml  # Monorepo configuration
```

## Documentation

- [Architecture Decision Records](docs/adr/) - Lab-wide design decisions
- [Design Discussions](docs/design/) - Technical design notes
- [App Catalog](docs/apps/) - Index of all applications

## Tech Stack

- **Language**: Python 3.10+
- **Engine**: Ursina (3D rendering)
- **Core Libraries**: jsonschema
- **Testing**: pytest
- **Package Management**: Poetry (monorepo)

## Contributing

Each app follows a PR-based workflow with simulated pull requests for documentation purposes. See individual app docs for specific guidelines.

## License

MIT
