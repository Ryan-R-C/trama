# Checks for developing Trama itself. Run from the repository root.
UV := uv run --project tools/trama
CONFIG := tools/trama/pyproject.toml
PY_PATHS := tools/trama _trama_dev

.PHONY: check lint format-check typecheck test imports secrets

check: lint format-check typecheck test imports secrets

lint:
	$(UV) ruff check --config $(CONFIG) $(PY_PATHS)

format-check:
	$(UV) ruff format --check --config $(CONFIG) $(PY_PATHS)

typecheck:
	$(UV) mypy --config-file $(CONFIG) tools/trama/src _trama_dev/tests

test:
	$(UV) pytest _trama_dev/tests -q

imports:
	$(UV) lint-imports

secrets:
	@command -v gitleaks >/dev/null || { echo "gitleaks not found: install it from https://github.com/gitleaks/gitleaks" >&2; exit 1; }
	gitleaks git --no-banner --redact
