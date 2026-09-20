.PHONY: up down build logs ps restart chaos

up:
	docker compose up --build

down:
	docker compose down -v

build:
	docker compose build

logs:
	docker compose logs -f

ps:
	docker compose ps

restart:
	docker compose restart

chaos:
	curl -X POST http://localhost:8010/chaos
