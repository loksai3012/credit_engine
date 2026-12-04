PYTHON ?= python
PIP ?= $(PYTHON) -m pip
PYTHONPATH := backend/src
export PYTHONPATH
export AUREL_DUCKDB_THREADS ?= 2
export AUREL_DUCKDB_MEMORY_LIMIT ?= 3GB
FORCE ?= 0

.PHONY: install data validate-data features train-application train-full-history train test lint api frontend docker-up demo clean-interim frontend-innovative frontend-classic

install:
	$(PIP) install -r backend/requirements.lock
	cd frontend && npm ci

data:
	$(PYTHON) -m aurel.data.download
	$(PYTHON) -m aurel.data.catalog

validate-data: data
	$(PYTHON) -m aurel.data.validate

features: validate-data
	$(PYTHON) -m aurel.features.build

train-application: features
	$(PYTHON) -m aurel.modeling.train --model application_only $(if $(filter 1,$(FORCE)),--force,)

train-full-history: features
	$(PYTHON) -m aurel.modeling.train --model full_history $(if $(filter 1,$(FORCE)),--force,)

train: features
	$(PYTHON) -m aurel.modeling.train --model application_only $(if $(filter 1,$(FORCE)),--force,)
	$(PYTHON) -m aurel.modeling.train --model full_history $(if $(filter 1,$(FORCE)),--force,)

demo:
	$(PYTHON) -m aurel.modeling.demo

test:
	$(PYTHON) -m pytest backend/tests
	cd frontend && npm test -- --run

lint:
	$(PYTHON) -m ruff check backend/src backend/tests

api:
	$(PYTHON) -m uvicorn aurel.api:app --host 127.0.0.1 --port 8000

frontend: frontend-innovative frontend-classic

frontend-innovative:
	cd frontend && npm run build:innovative

frontend-classic:
	cd frontend && npm run build:classic

docker-up:
	docker compose up --build --detach --wait

clean-interim:
	$(PYTHON) -m aurel.data.clean_interim
