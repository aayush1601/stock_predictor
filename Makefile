.PHONY: install install-ml run test lint fmt docker-up docker-down clean

install:            ## Install core (offline) dependencies
	pip install -r requirements.txt

install-ml:         ## Install heavy ML/NLP/RAG dependencies
	pip install -r requirements-ml.txt

run:                ## Start the API with autoreload
	uvicorn backend.app.main:app --reload --port 8000

test:               ## Run the test suite
	pytest -q

lint:               ## Static checks
	ruff check .

fmt:                ## Auto-format
	ruff check --fix .

docker-up:          ## Build & start the full stack
	docker compose -f deployment/docker/docker-compose.yml up --build

docker-down:
	docker compose -f deployment/docker/docker-compose.yml down

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache
