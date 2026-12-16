.PHONY: setup start stop status logs ui test test-m1 test-m2 demo-m1 lint format clean

setup:
	uv sync

# --wait blocks until the container healthcheck reports healthy.
start:
	docker compose up -d --wait

# Stops the container. The named volume (queues and messages) is kept.
stop:
	docker compose down

status:
	docker compose ps

logs:
	docker compose logs -f rabbitmq

# Opens the RabbitMQ management UI (login: mailroom / mailroom). macOS `open`.
ui:
	open http://localhost:15672

test:
	uv run pytest

test-m1:
	uv run pytest tests/test_m1_local_queue.py

# Needs the broker running (`make start`). One test restarts the RabbitMQ container.
test-m2:
	uv run pytest tests/test_m2_rabbitmq.py

demo-m1:
	uv run python -m mailroom.demo_local

lint:
	uv run ruff check
	uv run ruff format --check

format:
	uv run ruff format

# DESTRUCTIVE: also deletes the RabbitMQ data volume (every queue and message in it).
# Source code and your progress files are not touched.
clean:
	docker compose down --volumes
