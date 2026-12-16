# Mailroom: a message queues lab

A hands-on lab for learning message queues with Python and RabbitMQ.

Mailroom is the notification service for an online shop. Checkout currently sends order
confirmation emails inline, so it is slow and fails whenever the email provider does. Over
five milestones you move that work onto a queue and make it survive crashes, failures, and
duplicate deliveries.

Start with [docs/concepts.md](docs/concepts.md). Progress is tracked in
[LAB_STATE.md](LAB_STATE.md). Each milestone's brief appears in `docs/` when it is unlocked.

## Requirements

- [uv](https://docs.astral.sh/uv/) (installs Python 3.12 for you if needed)
- Docker with Docker Compose (RabbitMQ is used from Milestone 2)
- GNU Make (preinstalled on macOS and most Linux distributions)

## Setup

```bash
make setup                 # install dependencies into .venv
cp .env.example .env       # optional: only if you need different ports
make start                 # start RabbitMQ and wait until it is healthy
make ui                    # management UI at http://localhost:15672 (mailroom / mailroom)
```

## Commands

| Command | What it does |
|---|---|
| `make setup` | Install dependencies (`uv sync`) |
| `make start` | Start RabbitMQ in Docker and wait for its healthcheck |
| `make stop` | Stop RabbitMQ; queued messages are kept in the Docker volume |
| `make status` | Show container status |
| `make logs` | Follow RabbitMQ logs |
| `make ui` | Open the RabbitMQ management UI |
| `make test` | Run every test |
| `make test-m1` | Run the Milestone 1 tests |
| `make test-m2` | Run the Milestone 2 tests (needs `make start`; restarts the broker once) |
| `make demo-m1` | Compare synchronous and queued checkout timings |
| `make lint` / `make format` | Ruff lint and format |
| `make clean` | **Destructive:** stop RabbitMQ and delete its data volume (code is untouched) |

## Layout

```text
src/mailroom/
├── checkout.py        producer: the shop's checkout step
├── local_queue.py     Milestone 1: in-process queue and worker
├── rabbitmq_queue.py  Milestone 2: publish and consume EmailJobs on RabbitMQ
├── email_provider.py  fake third-party email API (slow, can fail)
├── models.py          Order and EmailJob
├── config.py          RabbitMQ settings from environment variables
└── demo_local.py      Milestone 1 timing demo
tests/                 one test file per milestone
docs/                  concepts and milestone briefs
```
