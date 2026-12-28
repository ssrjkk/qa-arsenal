# qa-arsenal — local validation and opt-in full integration suites.
# Run make deps once (or the target-specific deps-* command) before tests.

.DEFAULT_GOAL := check
PYTHON ?= python

ifeq ($(OS),Windows_NT)
VENV_PYTHON := .venv/Scripts/python.exe
else
VENV_PYTHON := .venv/bin/python
endif

.PHONY: test check test-hh-api test-hh-ui test-guap-py test-guap-go test-amocrm \
        deps deps-hh-api deps-hh-ui deps-guap-py deps-guap-go deps-amocrm

# Local checks: no live credentials, no browsers needed.
# CI additionally measures coverage, audits npm dependencies and runs Playwright.
check:
	cd hh/api && $(VENV_PYTHON) -m pytest -m "not integration" -q
	cd hh/ui && npm run test:unit && npm run typecheck && npm run lint
	cd guap/python && $(VENV_PYTHON) -m compileall -q api_client api_tests ui_tests unit_tests && $(VENV_PYTHON) -m pytest -q unit_tests/ && $(VENV_PYTHON) -m pytest --collect-only -q
	cd guap/go && go build ./... && go vet ./... && go test ./unit/...
	cd amocrm && $(VENV_PYTHON) -m compileall -q pipelines src tests unit_tests && $(VENV_PYTHON) -m pytest -q unit_tests/ && $(VENV_PYTHON) -m pytest --collect-only -q

# Full suites are explicitly requested and may need live test environments.
test: test-hh-api test-hh-ui test-guap-py test-guap-go test-amocrm

test-hh-api:
	cd hh/api && $(VENV_PYTHON) -m pytest

test-hh-ui:
	cd hh/ui && npm test

test-guap-py:
	cd guap/python && $(VENV_PYTHON) -m pytest

test-guap-go:
	cd guap/go && go test ./...

test-amocrm:
	cd amocrm && $(VENV_PYTHON) -m pytest

# Each Python target has its own dependency versions.
deps: deps-hh-api deps-hh-ui deps-guap-py deps-guap-go deps-amocrm

deps-hh-api:
	cd hh/api && $(PYTHON) -m venv .venv && $(VENV_PYTHON) -m pip install -r requirements.txt

deps-hh-ui:
	cd hh/ui && npm ci

deps-guap-py:
	cd guap/python && $(PYTHON) -m venv .venv && $(VENV_PYTHON) -m pip install -r requirements.txt

deps-guap-go:
	cd guap/go && go mod download

deps-amocrm:
	cd amocrm && $(PYTHON) -m venv .venv && $(VENV_PYTHON) -m pip install -r requirements.txt
