# Core Tooling Dependencies

- ursina (8.x) - 3D engine, on Panda3D
- jsonschema - Schema validation for DTOs
  - Translator functions for DTOs.
- pytest, pytest-cov, hypothesis - Testing
- black, isort, mypy (strict), pylint - Formatting, import order, type checking, linting
- sqlalchemy - When persistence is needed (future)
- Rely on poetry scripts. No make file.
- Tool configuration lives in `pyproject.toml`.
