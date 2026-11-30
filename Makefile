.PHONY: install test run docker-build clean

install:
	pip install -e ".[dev]"

test:
	pytest -v

run:
	uvicorn src.triage_workflow:create_app --factory --reload --port 8000

docker-build:
	docker build -t triage-workflow:latest .

clean:
	rm -rf .pytest_cache __pycache__ src/__pycache__ tests/__pycache__ triage_ledger.db
