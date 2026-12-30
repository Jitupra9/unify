.PHONY: help install install-frontend install-backend dev dev-frontend dev-backend build build-frontend lint lint-frontend migrate makemigrations test test-frontend test-backend clean

.DEFAULT_GOAL := help

FRONTEND_DIR := frontend
BACKEND_DIR := backend

help: ## Show available make commands
	@echo "Unify - Available Make Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

install: install-frontend install-backend ## Install frontend and backend dependencies

install-frontend: ## Install frontend dependencies
	@if [ -f $(FRONTEND_DIR)/package.json ]; then \
		cd $(FRONTEND_DIR) && npm install; \
	else \
		echo "No $(FRONTEND_DIR)/package.json found."; \
	fi

install-backend: ## Install backend dependencies
	@if [ -f $(BACKEND_DIR)/requirements.txt ]; then \
		cd $(BACKEND_DIR) && pip install -r requirements.txt; \
	elif [ -f $(BACKEND_DIR)/pyproject.toml ]; then \
		cd $(BACKEND_DIR) && pip install -e .; \
	elif [ -f $(BACKEND_DIR)/package.json ]; then \
		cd $(BACKEND_DIR) && npm install; \
	else \
		echo "Backend not initialized yet in $(BACKEND_DIR)/."; \
	fi

dev: ## Run frontend and backend dev servers together
	@$(MAKE) -j2 dev-frontend dev-backend

dev-frontend: ## Start frontend development server
	cd $(FRONTEND_DIR) && npm run dev

dev-backend: ## Start backend development server
	@if [ -f $(BACKEND_DIR)/manage.py ]; then \
		cd $(BACKEND_DIR) && python3 manage.py runserver; \
	elif [ -f $(BACKEND_DIR)/main.py ]; then \
		cd $(BACKEND_DIR) && uvicorn main:app --reload; \
	elif [ -f $(BACKEND_DIR)/app/main.py ]; then \
		cd $(BACKEND_DIR) && uvicorn app.main:app --reload; \
	elif [ -f $(BACKEND_DIR)/package.json ]; then \
		cd $(BACKEND_DIR) && npm run dev; \
	else \
		echo "Backend not initialized yet in $(BACKEND_DIR)/."; \
	fi

build: build-frontend ## Build the project

build-frontend: ## Build frontend for production
	cd $(FRONTEND_DIR) && npm run build

lint: lint-frontend ## Run linters

lint-frontend: ## Run frontend linter
	cd $(FRONTEND_DIR) && npm run lint

migrate: ## Run database migrations
	@if [ -f $(BACKEND_DIR)/manage.py ]; then \
		cd $(BACKEND_DIR) && python3 manage.py migrate; \
	elif [ -f $(BACKEND_DIR)/alembic.ini ]; then \
		cd $(BACKEND_DIR) && alembic upgrade head; \
	elif [ -f $(BACKEND_DIR)/prisma/schema.prisma ]; then \
		cd $(BACKEND_DIR) && npx prisma migrate dev; \
	else \
		echo "No migration tool found in $(BACKEND_DIR)/."; \
	fi

makemigrations: ## Create new database migrations (Django)
	@if [ -f $(BACKEND_DIR)/manage.py ]; then \
		cd $(BACKEND_DIR) && python3 manage.py makemigrations; \
	else \
		echo "No $(BACKEND_DIR)/manage.py found."; \
	fi

test: test-frontend test-backend ## Run all tests

test-frontend: ## Run frontend tests
	@if grep -q '"test"' $(FRONTEND_DIR)/package.json 2>/dev/null; then \
		cd $(FRONTEND_DIR) && npm test; \
	else \
		echo "No test script configured in $(FRONTEND_DIR)/package.json."; \
	fi

test-backend: ## Run backend tests
	@if [ -f $(BACKEND_DIR)/manage.py ]; then \
		cd $(BACKEND_DIR) && python3 manage.py test; \
	elif [ -d $(BACKEND_DIR)/tests ]; then \
		cd $(BACKEND_DIR) && pytest; \
	else \
		echo "No backend tests found in $(BACKEND_DIR)/."; \
	fi

clean: ## Remove build artifacts and caches
	rm -rf $(FRONTEND_DIR)/.next $(BACKEND_DIR)/__pycache__
	find $(BACKEND_DIR) -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
