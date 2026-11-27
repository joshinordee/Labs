.PHONY: setup start stop logs psql reset-db test test-m1 test-m2 lint format clean

setup:
	uv sync

# --wait blocks until the container healthcheck reports healthy.
start:
	docker compose up -d --wait

# Stops the container. The named volume (your lab data) is kept.
stop:
	docker compose down

logs:
	docker compose logs -f postgres

psql:
	docker compose exec postgres psql -U shopledger -d shopledger

# Drops and recreates the `public` schema of the LOCAL dev database,
# then applies every file in db/migrations/ in order.
reset-db:
	uv run python -m shopledger.migrate

test:
	uv run pytest

test-m1:
	uv run pytest tests/test_m1_schema.py

test-m2:
	uv run pytest tests/test_m2_reports.py

lint:
	uv run ruff check
	uv run ruff format --check

format:
	uv run ruff format

# DESTRUCTIVE: also deletes the Postgres data volume (all lab data in the dev database).
# Source code and your progress files are not touched.
clean:
	docker compose down --volumes
