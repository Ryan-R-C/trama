.PHONY: gen-schemas check

# Regenera os JSON Schemas dos contratos em src/trama/schemas/ (T-06).
gen-schemas:
	uv run --project tools/trama trama gen-schemas

# Never rewrites files: stale schemas fail test_schemas.py instead of being regenerated.
check:
	uv run --project tools/trama ruff check tools/trama _trama_dev
	uv run --project tools/trama ruff format --check tools/trama _trama_dev
	uv run --project tools/trama mypy --config-file tools/trama/pyproject.toml tools/trama/src _trama_dev/tests
	uv run --project tools/trama pytest _trama_dev/tests -q
	cd tools/trama && uv run lint-imports
	gitleaks git --no-banner --redact
