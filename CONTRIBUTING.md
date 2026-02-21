# Contributing to GELF Logger

Thanks for your interest in contributing! Here's how to get started.

## Development Setup

1. Fork and clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
3. Install Home Assistant development dependencies:
   ```bash
   pip install homeassistant pytest pytest-homeassistant-custom-component
   ```
4. Run the test suite:
   ```bash
   pytest tests/
   ```

## Making Changes

1. Create a branch from `main` for your work
2. Keep changes focused — one feature or fix per PR
3. Add or update tests for any new behavior
4. Ensure all tests pass before submitting

## Code Style

- Code is linted and formatted with [ruff](https://docs.astral.sh/ruff/):
  ```bash
  pip install ruff
  ruff check custom_components/ tests/
  ruff format custom_components/ tests/
  ```
- No third-party runtime dependencies (stdlib only)
- Python 3.12+
- Type hints where practical

## Pull Requests

- Write a clear description of what the change does and why
- Reference any related issues
- Keep PRs small and reviewable

## Reporting Issues

- Check existing issues before opening a new one
- Include your HA version, integration version, and GELF server type
- For bugs, include relevant log output and steps to reproduce

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
