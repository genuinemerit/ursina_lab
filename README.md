# Ursina Lab

An experimental laboratory for Ursina engine projects, prototypes, and explorations. This monorepo houses multiple applications built with shared architectural patterns and utilities.

## Philosophy

This lab emphasizes:

- **Clean Architecture**: Proper separation of concerns across all apps
- **Shared Learning**: Common patterns and utilities benefit all projects
- **Rapid Prototyping**: Quick iteration on game mechanics and visualizations
- **Production Mindset**: Even prototypes follow good engineering practices

## Applications

### Hex Inspector (v0.1.0 - In development)

A 3D hexagonal tile grid inspector for exploring hex-based game mechanics and showing the Saskan Lands on a map.

**Status**: Hex math and grid geometry (directions, edges, corners, hex ↔ km layout) complete and tested (PR-003). The app opens an Ursina window with a placeholder; grid rendering arrives in PR-005.
**Planned features**: flat-top hex grid in a km world frame (12x12 test bed, then the Saskan Lands at 40 km hexes), map data as layers and catalogs with history over time, 3D visualization, tile selection and inspection, camera controls
**Roadmap**: [apps/hex_inspector/docs/dev/overview.md](apps/hex_inspector/docs/dev/overview.md)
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

- Python 3.12 – 3.14 (developed on 3.14)
- [Poetry](https://python-poetry.org/) 2.0 or newer
- An OpenGL-capable display (Ursina/Panda3D)
- Git with SSH configured for GitHub

### Installation

```bash
# Clone the repository
git clone git@github.com:genuinemerit/ursina_lab.git
cd ursina_lab

# Install all dependencies (including dev tools)
poetry install

# Run an application
poetry run hex-inspector
```

## Development

```bash
# Run tests for all apps
poetry run pytest

# Run tests with coverage (sources configured in pyproject.toml)
poetry run pytest --cov --cov-report=term-missing

# Format, type-check, lint
poetry run black .
poetry run mypy
poetry run pylint hex_inspector shared

# Optionally activate the virtualenv in your shell (wraps `poetry env activate`)
source poetry_activate
# ...and leave it with
deactivate
```

`poetry run` works without activation, so activating is only a convenience.

## Project Structure

```text
ursina_lab/
├── apps/
│   └── hex_inspector/
│       ├── src/hex_inspector/   # App package (domain/, data/, presentation/, infrastructure/)
│       ├── tests/               # Tests mirroring the layer layout
│       └── docs/                # App docs; dev/ holds per-PR write-ups
├── shared/                      # Shared utilities and code
├── docs/                        # Lab-wide ADRs and design notes
├── pyproject.toml               # Monorepo configuration (PEP 621 + Poetry)
└── poetry_activate              # Optional venv activation helper
```

## Documentation

- [Architecture Decision Records](docs/adr/) - Lab-wide design decisions
- [Design Discussions](docs/design/) - Technical design notes
- [App Catalog](docs/apps/) - Index of all applications

## Tech Stack

- **Language**: Python 3.12+ (3.14 primary)
- **Engine**: Ursina 8 (on Panda3D)
- **Core Libraries**: jsonschema
- **Testing**: pytest, hypothesis, pytest-cov
- **Code Quality**: black, mypy (strict), pylint
- **Package Management**: Poetry 2 (monorepo)

## Contributing

Each app follows a PR-based workflow with simulated pull requests for documentation purposes. See individual app docs for specific guidelines.

## License

MIT
