.PHONY: dev test lint

dev:
	python scripts/dev.py

test:
	cd backend && python -m pytest

lint:
	cd backend && python -m ruff check app tests
