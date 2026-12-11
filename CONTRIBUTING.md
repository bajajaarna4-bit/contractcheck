# Contributing to contractcheck

Thank you for your interest in contributing to `contractcheck`!

## Development Setup

```bash
git clone https://github.com/contractcheck/contractcheck.git
cd contractcheck
python -m venv .venv
# On Windows: .venv\Scripts\activate
# On macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

## Running Checks

Before opening a pull request, please ensure all checks pass:

```bash
ruff check src tests examples
mypy src
pytest tests
python examples/demo_contractcheck.py
```

## Guidelines

- Keep `contractcheck` free of required third-party runtime dependencies (Python 3.11+ stdlib only).
- Add type annotations to all public and internal functions (`mypy --strict` must pass).
- Write unit and integration tests for any new validation rules, auth mechanisms, or CLI flags.
- Follow existing code style and keep functions focused and readable.
