# Standard developer interface. Run `just` to list recipes; CI runs the same ones.
# Checks run offline against the synced environment: run `just sync` first.

default:
    @just --list

# Install locked dependencies (the linkcheck group is deliberately not installed)
sync:
    uv sync --locked

# Verify uv.lock is consistent with pyproject.toml
lock-check:
    uv lock --check

# Ruff lint (does not modify files)
lint:
    uv run --offline --no-sync ruff check .

# Verify formatting (does not modify files)
format-check:
    uv run --offline --no-sync ruff format --check .

# Apply formatting
format:
    uv run --offline --no-sync ruff format .

# Unit tests (offline)
test:
    uv run --offline --no-sync pytest -q

# Dataset schema, duplicates and exclusions
validate:
    uv run --offline --no-sync python scripts/validate_data.py

# Fail if README.md is out of date with the data
readme-check:
    uv run --offline --no-sync python scripts/build_readme.py --check

# Every 2017 bookmark is still accounted for
reconcile-bookmarks:
    uv run --offline --no-sync python scripts/validate_data.py --reconcile-bookmarks

# Regenerate README.md from the data
readme:
    uv run --offline --no-sync python scripts/build_readme.py

# Lint, formatting, tests and every content integrity check
check: lint format-check test validate readme-check reconcile-bookmarks

# Reproduce the applicable CI checks locally (CI also verifies the environment is isolated)
ci-checks: lock-check sync check
