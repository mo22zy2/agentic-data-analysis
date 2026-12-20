.PHONY: install check lint format-check type test

install:
	python -m pip install -e ".[dev]"

check: lint format-check type test

lint:
	ruff check .

format-check:
	ruff format --check .

type:
	mypy --strict .

test:
	pytest -q
