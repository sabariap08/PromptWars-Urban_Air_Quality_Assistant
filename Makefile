.PHONY: setup backend-install backend-test backend-lint backend-typecheck backend-run frontend-install frontend-test frontend-build frontend-lint frontend-typecheck test lint audit clean dist-zip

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

clean:
	rm -rf .cache .mypy_cache .ruff_cache .pytest_cache coverage
	find . -type d \( -name node_modules -o -name dist -o -name coverage -o -name .cache -o -name .mypy_cache -o -name .ruff_cache -o -name .pytest_cache -o -name '*.egg-info' -o -name __pycache__ \) -prune -exec rm -rf {} +
	find . -type f \( -name '*.pyc' -o -name '*.pyo' \) -exec rm -f {} +

dist-zip:
	git archive --format=zip -o ../submission.zip HEAD
