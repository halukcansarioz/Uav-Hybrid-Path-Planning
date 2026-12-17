# Contributing to Uav-Hybrid-Path-Planning

Thank you for considering contributing to this project!

## Development Setup

1. Ensure you have **Python 3.10 or newer** installed.
2. Fork and clone the repository:
   ```bash
   git clone https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning.git
   cd Uav-Hybrid-Path-Planning
   ```
3. Install Python dependencies:
   ```bash
   pip install -r Kod/requirements.txt
   ```

## Running Tests

Before opening a Pull Request, verify that all unit tests pass locally:

```bash
python -m unittest discover -s Kod/tests -p "test_*.py" -v
```

You can also run syntax compilation checks:

```bash
python -m compileall -q Kod
```

## Pull Request Process

1. Create a dedicated branch from `main` using a descriptive prefix (`feat/`, `fix/`, `docs/`, `ci/`, `chore/`).
2. Keep changes focused and avoid unrelated edits.
3. Add or update unit tests under `Kod/tests/` when modifying algorithm or utility code.
4. Ensure all CI checks pass and fill out the Pull Request template clearly.

## Security Issues

Please do not report security vulnerabilities via public issues. Refer to `SECURITY.md` for responsible disclosure instructions.
