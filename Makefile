.PHONY: setup backend-install backend-test backend-lint backend-typecheck backend-quality backend-coverage backend-audit backend-run frontend-install frontend-test frontend-coverage frontend-build frontend-lint frontend-typecheck frontend-audit test lint audit gate clean dist-zip

BACKEND := backend
FRONTEND := frontend

setup: backend-install frontend-install

backend-install:
	cd $(BACKEND) && python -m pip install -r requirements.lock.txt

backend-test:
	cd $(BACKEND) && python -m pytest -q

backend-lint:
	cd $(BACKEND) && ruff check .
	cd $(BACKEND) && ruff format --check .
	cd $(BACKEND) && python -m bandit -q -r app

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

backend-quality:
	cd $(BACKEND) && python -m scripts.audit_quality
	cd $(BACKEND) && python -m scripts.audit_statements
	cd $(BACKEND) && python -m radon cc -n C app
	cd $(BACKEND) && python -m pylint --disable=all --enable=duplicate-code app

backend-coverage:
	cd $(BACKEND) && python -m pytest -q --cov=app --cov-report=term --cov-fail-under=96

backend-audit:
	cd $(BACKEND) && python -m pip_audit -r requirements.lock.txt --disable-pip --no-deps --progress-spinner off --timeout 60

frontend-coverage:
	npm --prefix $(FRONTEND) run test:coverage

frontend-audit:
	npm --prefix $(FRONTEND) audit --audit-level=high

test: backend-test frontend-test

lint: backend-lint backend-typecheck frontend-lint frontend-typecheck

audit: gate

gate:
	python scripts/gate.py

clean:
	rm -rf .cache .mypy_cache .ruff_cache .pytest_cache coverage
	find . -type d \( -name node_modules -o -name dist -o -name coverage -o -name .cache -o -name .mypy_cache -o -name .ruff_cache -o -name .pytest_cache -o -name '*.egg-info' -o -name __pycache__ \) -prune -exec rm -rf {} +
	find . -type f \( -name '*.pyc' -o -name '*.pyo' \) -exec rm -f {} +

dist-zip:
	git archive --format=zip -o ../submission.zip HEAD
