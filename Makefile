.PHONY: setup backend-install backend-test backend-lint backend-typecheck backend-run frontend-install frontend-test frontend-build frontend-lint frontend-typecheck test lint audit

BACKEND := backend
FRONTEND := frontend

setup: backend-install frontend-install

backend-install:
	cd $(BACKEND) && python -m pip install -e ".[dev]"

backend-test:
	cd $(BACKEND) && python -m pytest -q

backend-lint:
	cd $(BACKEND) && ruff check .
	cd $(BACKEND) && ruff format --check .

backend-typecheck:
	cd $(BACKEND) && mypy app

backend-run:
	cd $(BACKEND) && python -m uvicorn app.main:app --reload

frontend-install:
	npm --prefix $(FRONTEND) install

frontend-test:
	npm --prefix $(FRONTEND) run test -- --run

frontend-build:
	npm --prefix $(FRONTEND) run build

frontend-lint:
	npm --prefix $(FRONTEND) run lint

frontend-typecheck:
	npm --prefix $(FRONTEND) run typecheck

test: backend-test frontend-test

lint: backend-lint backend-typecheck frontend-lint frontend-typecheck

audit: lint test frontend-build
