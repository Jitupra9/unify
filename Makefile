# Unify — Root developer commands. Each target shells into the existing workspace commands;
# nothing here reimplements install, lint, test, or migrate logic.
#
#   make help
#   make install / install-frontend / install-web / install-mobile / install-backend
#   make infra-up / infra-down          (compose Postgres + Redis only; volumes kept on down)
#   make docker-up / docker-down        (full stack: Postgres + Redis + FastAPI + Next.js)
#   make dev / dev-web / dev-mobile / dev-backend
#   make lint / lint-web / lint-mobile / lint-backend
#   make test / test-backend / test-web / test-mobile
#   make build-web / migrate / makemigrations / migrate-down / migrate-history / seed / check
#   make clean
#
# Ports: Backend :8000, Web :3000, Postgres :5432, Redis :6379.

.DEFAULT_GOAL := help
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
WEB := $(ROOT)/frontend/web
MOBILE := $(ROOT)/frontend/mobile
BACKEND := $(ROOT)/backend
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml

VENV := $(BACKEND)/.venv
PYTHON := $(if $(wildcard $(VENV)/bin/python3),$(VENV)/bin/python3,python3)
PIP := $(if $(wildcard $(VENV)/bin/pip),$(VENV)/bin/pip,pip)
UVICORN := $(if $(wildcard $(VENV)/bin/uvicorn),$(VENV)/bin/uvicorn,uvicorn)
ALEMBIC := $(if $(wildcard $(VENV)/bin/alembic),$(VENV)/bin/alembic,alembic)
PYTEST := $(if $(wildcard $(VENV)/bin/pytest),$(VENV)/bin/pytest,pytest)

.PHONY: help install install-frontend install-web install-mobile install-backend \
	infra-up infra-down docker-up docker-down docker-build docker-logs \
	dev dev-frontend dev-web dev-mobile dev-backend \
	lint lint-frontend lint-web lint-mobile lint-backend \
	test test-frontend test-web test-mobile test-backend \
	build build-frontend build-web \
	migrate makemigrations migrate-down migrate-history seed check clean

help:
	@printf '%s\n' \
		'Unify — developer commands' \
		'' \
		'  make install              Install web, mobile, and backend dependencies' \
		'  make install-frontend     npm install in frontend/web and frontend/mobile' \
		'  make install-web          npm install in frontend/web' \
		'  make install-mobile       npm install in frontend/mobile' \
		'  make install-backend      Create backend/.venv and install requirements.txt' \
		'  make infra-up             Start local Postgres 16 + Redis 7 (docker-compose.yml)' \
		'  make infra-down           Stop Postgres + Redis containers; volumes stay' \
		'  make docker-up            Start full stack (Postgres, Redis, FastAPI, Next.js)' \
		'  make docker-down          Stop all Docker Compose services; volumes stay' \
		'  make docker-build         Rebuild Docker Compose images' \
		'  make docker-logs          Tail Docker Compose logs (all services)' \
		'  make dev                  Run Next.js web (:3000) and FastAPI backend (:8000) together' \
		'  make dev-web              Start Next.js web dev server (port 3000)' \
		'  make dev-mobile           Start Expo mobile & tablet dev server' \
		'  make dev-backend          Start FastAPI uvicorn server with reload (port 8000)' \
		'  make lint                 Run web, mobile, and backend checks (all run, even if one fails)' \
		'  make lint-web             ESLint in frontend/web' \
		'  make lint-mobile          Expo lint in frontend/mobile' \
		'  make lint-backend         Python syntax/compile check across backend/app' \
		'  make test                 Run backend pytest + web + mobile checks (all run, even if one fails)' \
		'  make test-backend         Run FastAPI pytest suite (backend/tests)' \
		'  make test-web             Typecheck and production-build frontend/web' \
		'  make test-mobile          TypeScript check in frontend/mobile' \
		'  make build-web            Next.js production build' \
		'  make migrate              Apply Alembic migrations (alembic upgrade head)' \
		'  make makemigrations       Create new Alembic migration (usage: make makemigrations m="msg")' \
		'  make migrate-down         Rollback last Alembic migration by 1 revision' \
		'  make migrate-history      Show Alembic migration history' \
		'  make seed                 Seed initial demo users, posts, articles, opinions, and polls' \
		'  make check                Verify FastAPI app import and Alembic migration state' \
		'  make clean                Remove build artifacts, .next, .expo, and __pycache__'

install: install-frontend install-backend

install-frontend: install-web install-mobile

install-web:
	cd "$(WEB)" && npm install --no-fund

install-mobile:
	cd "$(MOBILE)" && npm install --no-fund

install-backend:
	@if [[ ! -x "$(VENV)/bin/python3" ]]; then python3 -m venv "$(VENV)"; fi
	"$(PIP)" install --upgrade pip
	"$(PIP)" install -r "$(BACKEND)/requirements.txt"

# PostgreSQL and Redis only. Volumes are preserved on down.
infra-up:
	$(COMPOSE) up -d --wait postgres redis
	@echo "Postgres: 127.0.0.1:5432  Redis: 127.0.0.1:6379"
	@echo "Match backend/.env DATABASE_URL and REDIS_URL to those ports."

infra-down:
	$(COMPOSE) stop postgres redis

docker-up:
	$(COMPOSE) up -d --build

docker-down:
	$(COMPOSE) down

docker-build:
	$(COMPOSE) build

docker-logs:
	$(COMPOSE) logs -f

dev:
	@$(MAKE) --no-print-directory -j2 dev-web dev-backend

dev-frontend: dev-web

dev-web:
	cd "$(WEB)" && npm run dev

dev-mobile:
	cd "$(MOBILE)" && npm run dev

dev-backend:
	cd "$(BACKEND)" && "$(UVICORN)" app.main:app --reload --host 0.0.0.0 --port 8000

# Each target runs even when another fails (-k), so one failure never hides another.
lint:
	@$(MAKE) --no-print-directory -k lint-web lint-mobile lint-backend

lint-frontend: lint-web

lint-web:
	cd "$(WEB)" && npm run lint

lint-mobile:
	cd "$(MOBILE)" && npm run lint

lint-backend:
	cd "$(BACKEND)" && "$(PYTHON)" -m compileall -q app tests

test:
	@$(MAKE) --no-print-directory -k test-backend test-web test-mobile

test-frontend: test-web

test-backend:
	cd "$(BACKEND)" && "$(PYTEST)" -v

test-web:
	cd "$(WEB)" && npx tsc --noEmit && npm run build

test-mobile:
	cd "$(MOBILE)" && npx tsc --noEmit

build: build-web

build-frontend: build-web

build-web:
	cd "$(WEB)" && npm run build

migrate:
	cd "$(BACKEND)" && "$(ALEMBIC)" upgrade head

makemigrations:
	cd "$(BACKEND)" && "$(ALEMBIC)" revision --autogenerate -m "$(or $(m),auto_migration)"

migrate-down:
	cd "$(BACKEND)" && "$(ALEMBIC)" downgrade -1

migrate-history:
	cd "$(BACKEND)" && "$(ALEMBIC)" history --verbose

seed:
	cd "$(BACKEND)" && "$(PYTHON)" -c "from app.core.database import SessionLocal, Base, engine; from app.services.seed import seed_database; Base.metadata.create_all(bind=engine); db = SessionLocal(); seed_database(db); db.close(); print('Seed complete.')"

check:
	cd "$(BACKEND)" && "$(PYTHON)" -m compileall -q app
	cd "$(BACKEND)" && "$(ALEMBIC)" heads

clean:
	rm -rf "$(WEB)/.next" "$(MOBILE)/.expo" "$(BACKEND)/test_uploads" "$(BACKEND)"/*.db
	find "$(BACKEND)" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
