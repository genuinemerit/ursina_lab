# DD-001: Project Scaffolding and Initial Setup

**Status:** Done — Jan-2026
**Type:** Infrastructure

> **Historical note (22-Dec-2026):** this DD was written before the current DD format. The work is done; the checklists are kept as written, not ticked. The README template below was replaced by the current `README.md`; its `apps/saskan_grid/docs/` folder was never made (all docs live in `docs/`), and the project now works on `develop` only, with no feature branches. Where this document and the code differ, `CLAUDE.md` and the later DDs are current.

---

## Overview

Bootstrap the Saskan Grid project with Poetry, dependency management, Git/GitHub setup, directory structure, and foundational documentation.

This DD establishes the project foundation and ensures all tooling is properly configured before development begins.

---

## Scope

**Included:**

- Poetry project initialization with dependencies
- Complete directory structure per architecture
- Git repository initialization and GitHub remote setup
- SSH authentication verification
- README with project vision
- ADRs 001-004 (review and finalization)
- Basic .gitignore

**Excluded:**

- Any actual implementation code
- CI/CD configuration (future DD)
- Domain model stubs (DD-002)

---

### Tasks Checklist

#### 1. Poetry Setup

- [ ] Initialize Poetry project: `poetry init`
  - Project name: `ursina_lab`
  - Version: `0.1.0`
  - Description: "A hexagonal tile grid inspector built with Ursina engine"
  - Python: `^3.10` (or your preferred version)
- [ ] Add core dependencies:
  - [ ] `poetry add ursina`
  - [ ] `poetry add jsonschema`
- [ ] Add dev dependencies:
  - [ ] `poetry add --group dev pytest`
  - [ ] `poetry add --group dev pytest-cov` (for coverage reporting)
- [ ] Configure Poetry scripts in `pyproject.toml`:

```toml
 [tool.poetry]
name = "ursina-lab"
version = "0.1.0"
description = "Experimental lab for Ursina engine projects and prototypes"
authors = ["Your Name <your.email@example.com>"]
packages = [
    { include = "saskan_grid", from = "apps/saskan_grid/src" },
    { include = "shared" }
]

[tool.poetry.dependencies]
python = "^3.10"
ursina = "^7.0.0"
jsonschema = "^4.20.0"

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-cov = "^4.1.0"

[tool.poetry.scripts]
saskan-grid = "saskan_grid.main:main"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"
```

- [ ] Verify environment: `poetry install`

#### 2. Directory Structure

- [ ] Create complete directory tree:

```text
ursina_lab/
├── docs/
│   ├── adr/                    # Lab-wide architectural decisions
│   ├── design/                 # Lab-wide design discussions
│   │   └── .gitkeep
│   └── apps/                   # Per-app documentation index
│       └── .gitkeep
├── apps/
│   └── saskan_grid/
│       ├── docs/               # App-specific docs
│       │   ├── dev/            # App-specific pull requests
│       │   ├── user/
│       │   │   └── .gitkeep
│       │   └── README.md       # App-specific readme
│       ├── src/
│       │   └── saskan_grid/
│       │       ├── __init__.py
│       │       ├── domain/
│       │       │   ├── __init__.py
│       │       │   ├── models/
│       │       │   │   └── __init__.py
│       │       │   └── services/
│       │       │       └── __init__.py
│       │       ├── data/
│       │       │   ├── __init__.py
│       │       │   ├── dtos/
│       │       │   │   └── __init__.py
│       │       │   ├── schemas/
│       │       │   │   └── __init__.py
│       │       │   └── repositories/
│       │       │       └── __init__.py
│       │       ├── presentation/
│       │       │   ├── __init__.py
│       │       │   ├── entities/
│       │       │   │   └── __init__.py
│       │       │   ├── controllers/
│       │       │   │   └── __init__.py
│       │       │   └── camera/
│       │       │       └── __init__.py
│       │       └── infrastructure/
│       │           ├── __init__.py
│       │           ├── config/
│       │           │   └── __init__.py
│       │           └── persistence/
│       │               └── __init__.py
│       └── tests/
│           ├── __init__.py
│           ├── domain/
│           │   └── __init__.py
│           ├── data/
│           │   └── __init__.py
│           └── presentation/
│               └── __init__.py
├── shared/                     # Shared utilities across apps
│   ├── __init__.py
│   └── utils/
│       └── __init__.py
├── .gitignore
├── pyproject.toml              # Monorepo Poetry configuration
└── README.md                   # Lab overview and app catalog
  ```

#### 3. Git & GitHub Setup

- [ ] Initialize Git repository: `git init`
- [ ] Create `.gitignore` with Python/Poetry patterns:

```gitignore
  # Python
  __pycache__/
  *.py[cod]
  *$py.class
  *.so
  .Python
  
  # Virtual environments
  .venv/
  venv/
  ENV/

  # IDE
  .vscode/
  .idea/
  *.swp
  *.swo
  *~
  
  # Testing
  .pytest_cache/
  .coverage
  htmlcov/
  
  # OS
  .DS_Store
  Thumbs.db
```

- [ ] Verify SSH setup for GitHub:
  - [ ] Check existing keys: `ls -al ~/.ssh`
  - [ ] Test connection: `ssh -T git@github.com-main`
  - [ ] If needed, generate new key: `ssh-keygen -t ed25519 -C "your_email@example.com"`
  - [ ] Add key to ssh-agent and GitHub account
- [ ] Create GitHub repository (via web interface or `gh` CLI)
- [ ] Add remote: `git remote add origin git@github.com-main:genuinemerit/ursina_lab.git`
- [ ] Initial commit structure:

```bash
  git add .
  git commit -m "chore: initial project scaffolding (PR-001)"
  git branch -M main
  git push -u origin main
```

#### 4. README.md

- [ ] Create comprehensive README with:
  - [ ] Project title and tagline
  - [ ] Vision statement
  - [ ] Features (current and planned)
  - [ ] Technical architecture overview
  - [ ] Prerequisites
  - [ ] Installation instructions
  - [ ] Usage (placeholder for now)
  - [ ] Development workflow
  - [ ] Documentation links
  - [ ] License (if applicable)

#### 5. ADR Review & Finalization

- [ ] Review ADR-001 through ADR-004 with architect
- [ ] Update status from "Proposed" to "Accepted" in all ADRs
- [ ] Ensure ADRs are committed in `docs/adr/`

---

### README.md Template

```markdown
# Ursina Lab

An experimental laboratory for Ursina engine projects, prototypes, and explorations. This monorepo houses multiple applications built with shared architectural patterns and utilities.

## Philosophy

This lab emphasizes:
- **Clean Architecture**: Proper separation of concerns across all apps
- **Shared Learning**: Common patterns and utilities benefit all projects
- **Rapid Prototyping**: Quick iteration on game mechanics and visualizations
- **Production Mindset**: Even prototypes follow good engineering practices

## Applications

### 🎯 Saskan Grid (v0.1.0 - Active)
A 3D hexagonal tile grid inspector for exploring hex-based game mechanics.

**Status**: Initial prototype  
**Features**: 12×12 flat-top hex grid, 3D visualization, tile inspection, camera controls  
**Docs**: [apps/saskan_grid/docs/](apps/saskan_grid/docs/)

### 🔮 Future Apps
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

# Clone the repository
git clone git@github.com:genuinemerit/ursina_lab.git
cd ursina_lab

# Install all dependencies
poetry install

# Run an application
poetry run saskan-grid

## Development


# Run tests for all apps
poetry run pytest

# Run tests with coverage
poetry run pytest --cov=apps --cov=shared tests/

# Activate virtual environment
poetry shell


## Project Structure

ursina_lab/
├── apps/           # Individual applications
├── shared/         # Shared utilities and code
├── docs/           # Lab-wide documentation
└── pyproject.toml  # Monorepo configuration

## Documentation

- [Architecture Decision Records](docs/adr/) - Lab-wide design decisions
- [Design Discussions](docs/references/) - Technical design notes
- [App Catalog](docs/apps/) - Index of all applications

## Tech Stack

- **Language**: Python 3.10+
- **Engine**: Ursina (3D rendering)
- **Core Libraries**: jsonschema
- **Testing**: pytest
- **Package Management**: Poetry (monorepo)
- **IDE**: VS Code, DBeaver

## Contributing

Each app follows a PR-based workflow with simulated pull requests for documentation purposes. See individual app docs for specific guidelines.

## License

MIT

---

*A laboratory for learning, experimenting, and building with Ursina.*
```

---

### Acceptance Criteria

**Must have:**

- [ ] Poetry project successfully initializes and installs all dependencies
- [ ] Complete directory structure matches architecture design
- [ ] Git repository initialized with sensible .gitignore
- [ ] GitHub remote repository created and connected
- [ ] SSH authentication to GitHub verified and working
- [ ] Initial commit pushed to `main` branch
- [ ] README.md is clear, comprehensive, and accurate
- [ ] All four ADRs reviewed and marked "Accepted"

**Nice to have:**

- [ ] Poetry scripts tested and working
- [ ] README includes badge placeholders (build status, coverage, etc.)

---

### Implementation Notes

**For Claude Code:**

1. Start in an empty directory or verify existing directory is clean
2. Use `poetry init` interactively or with flags for automation
3. Create directory structure first, then initialize Git (prevents confusion)
4. Test SSH connection before attempting git push
5. Commit ADRs as part of initial commit (they're foundational documentation)

**SSH Troubleshooting:**

- If `ssh -T git@github.com` fails, check `~/.ssh/config`
- Ensure key is added to ssh-agent: `ssh-add ~/.ssh/id_ed25519`
- Verify key is added to GitHub account settings

**Poetry Tips:**

- Lock file (`poetry.lock`) should be committed for applications
- Use `--group dev` for development-only dependencies
- Verify environment with `poetry env info`

---

### Post-DD Verification

After merging (simulated):

1. Fresh clone in new directory: `git clone git@github.com:yourusername/ursina_lab.git`
2. Run `poetry install` to verify setup works from clean slate
3. Verify all directories exist and __init__.py files are in place
4. Confirm ADRs are readable and properly formatted
