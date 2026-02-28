# ============================================================
# VirtualBiz — Project Makefile
# Run `make help` to see all available commands.
# ============================================================

.PHONY: help dev stop logs test test-backend test-node test-frontend \
        migrate migrate-down db-reset seed lint format typecheck \
        build push clean health node-register node-status

COMPOSE := docker compose -f infrastructure/docker-compose.yml
CONTROL  := $(COMPOSE) exec -T api
API_URL  := http://localhost:8000/api/v1

# ── Colours ──────────────────────────────────────────────────────────────────
GREEN  := \033[0;32m
YELLOW := \033[1;33m
BLUE   := \033[0;34m
RESET  := \033[0m

##@ General

help: ## Show this help message
	@awk 'BEGIN {FS = ":.*##"; printf "\n$(BLUE)Usage:$(RESET)\n  make $(YELLOW)<target>$(RESET)\n"} \
	     /^[a-zA-Z_-]+:.*?##/ { printf "  $(GREEN)%-22s$(RESET) %s\n", $$1, $$2 } \
	     /^##@/ { printf "\n$(BLUE)%s$(RESET)\n", substr($$0, 5) }' $(MAKEFILE_LIST)

##@ Development

dev: ## Start all services (detached)
	@echo "$(GREEN)Starting VirtualBiz...$(RESET)"
	$(COMPOSE) up -d
	@echo ""
	@echo "  Dashboard:  http://localhost:3000"
	@echo "  API docs:   http://localhost:8000/api/docs"
	@echo "  API health: http://localhost:8000/health"

dev-logs: ## Follow all service logs
	$(COMPOSE) logs -f

stop: ## Stop all services
	$(COMPOSE) down

restart: ## Restart all services
	$(COMPOSE) restart

shell-api: ## Open bash shell in API container
	$(COMPOSE) exec api bash

shell-db: ## Open psql in database container
	$(COMPOSE) exec postgres psql -U vbiz virtualbiz

##@ Database & Migrations

migrate: ## Apply all pending migrations
	@echo "$(GREEN)Applying migrations...$(RESET)"
	$(CONTROL) alembic upgrade head

migrate-down: ## Roll back one migration
	$(CONTROL) alembic downgrade -1

migrate-status: ## Show migration status
	$(CONTROL) alembic current
	$(CONTROL) alembic history --verbose

migrate-new: ## Create a new migration (NAME=your_description)
	@test -n "$(NAME)" || (echo "$(YELLOW)Usage: make migrate-new NAME=add_your_description$(RESET)" && exit 1)
	$(CONTROL) alembic revision --autogenerate -m "$(NAME)"

db-reset: ## ⚠ DANGER: Drop and recreate database (dev only)
	@read -p "⚠ This will DESTROY all data. Continue? [y/N] " confirm && \
	  [ "$$confirm" = "y" ] || exit 1
	$(COMPOSE) exec postgres psql -U vbiz -c "DROP DATABASE IF EXISTS virtualbiz;"
	$(COMPOSE) exec postgres psql -U vbiz -c "CREATE DATABASE virtualbiz;"
	$(CONTROL) alembic upgrade head
	@echo "$(GREEN)Database reset complete.$(RESET)"

seed: ## Seed database with demo data
	$(CONTROL) python scripts/seed_demo.py

##@ Testing

test: test-backend test-node test-frontend ## Run all tests

test-backend: ## Run control plane tests
	@echo "$(GREEN)Running backend tests...$(RESET)"
	cd control-plane && \
	  SECRET_KEY="test-secret-32-bytes-minimum!!!" \
	  ENCRYPTION_KEY="Oy_yiQjVygHRCvZBzL3FPDXHKU9Ei0qqsW1kDAzgDR4=" \
	  pytest tests/ -v --tb=short --cov=app --cov-report=term-missing

test-node: ## Run execution node tests
	@echo "$(GREEN)Running execution node tests...$(RESET)"
	cd execution-node && \
	  NODE_ID="00000000-0000-0000-0000-000000000000" \
	  NODE_TOKEN="test" \
	  CONTROL_PLANE_URL="http://localhost:8000/api/v1" \
	  pytest tests/ -v --tb=short

test-frontend: ## Run frontend type check
	@echo "$(GREEN)Checking frontend types...$(RESET)"
	cd frontend && npx tsc --noEmit

test-watch: ## Run backend tests in watch mode
	cd control-plane && \
	  SECRET_KEY="test-secret-32-bytes-minimum!!!" \
	  ENCRYPTION_KEY="Oy_yiQjVygHRCvZBzL3FPDXHKU9Ei0qqsW1kDAzgDR4=" \
	  pytest tests/ -v --tb=short -f

##@ Code Quality

lint: ## Run linters on all code
	@echo "$(GREEN)Linting Python...$(RESET)"
	cd control-plane && pip install ruff -q && ruff check app/ tests/
	cd execution-node && ruff check node/ tests/

format: ## Auto-format all Python code
	cd control-plane && ruff format app/ tests/
	cd execution-node && ruff format node/ tests/

typecheck: ## Run mypy type checking
	cd control-plane && mypy app/ --ignore-missing-imports

##@ Build & Deploy

build: ## Build all Docker images
	@echo "$(GREEN)Building images...$(RESET)"
	$(COMPOSE) build

build-api: ## Build only the API image
	$(COMPOSE) build api

build-frontend: ## Build only the frontend image
	$(COMPOSE) build frontend

push: ## Push images to registry (set REGISTRY env var)
	@test -n "$(REGISTRY)" || (echo "$(YELLOW)Usage: make push REGISTRY=ghcr.io/yourorg$(RESET)" && exit 1)
	docker tag virtualbiz/api:latest $(REGISTRY)/api:latest
	docker tag virtualbiz/frontend:latest $(REGISTRY)/frontend:latest
	docker push $(REGISTRY)/api:latest
	docker push $(REGISTRY)/frontend:latest

##@ Node Management

node-register: ## Register a new execution node (BUSINESS_ID= TOKEN= required)
	@test -n "$(BUSINESS_ID)" || (echo "$(YELLOW)Usage: make node-register BUSINESS_ID=uuid TOKEN=your_jwt$(RESET)" && exit 1)
	@test -n "$(NODE_NAME)" || (eval "NODE_NAME=node-$(shell hostname)")
	@curl -s -X POST "$(API_URL)/execution-node/register" \
	  -H "Authorization: Bearer $(TOKEN)" \
	  -H "Content-Type: application/json" \
	  -d "{\"business_id\": \"$(BUSINESS_ID)\", \"node_name\": \"$(NODE_NAME)\"}" \
	  | python3 -m json.tool

node-status: ## Check status of all execution nodes (BUSINESS_ID= TOKEN= required)
	@curl -s "$(API_URL)/execution-node/status" \
	  -H "Authorization: Bearer $(TOKEN)" \
	  | python3 -m json.tool

##@ Secrets

gen-secret-key: ## Generate a new SECRET_KEY
	@python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))"

gen-encryption-key: ## Generate a new ENCRYPTION_KEY (Fernet)
	@python3 -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"

gen-all-keys: gen-secret-key gen-encryption-key ## Generate both keys

##@ Monitoring

health: ## Check health of all services
	@echo "$(GREEN)API health:$(RESET)"
	@curl -s http://localhost:8000/health | python3 -m json.tool || echo "$(YELLOW)API not responding$(RESET)"
	@echo ""
	@echo "$(GREEN)Service status:$(RESET)"
	@$(COMPOSE) ps

logs-api: ## Tail API container logs
	$(COMPOSE) logs -f api

logs-worker: ## Tail Celery worker logs
	$(COMPOSE) logs -f celery-worker

##@ Cleanup

clean: ## Remove stopped containers and dangling images
	$(COMPOSE) down --remove-orphans
	docker image prune -f

clean-all: ## ⚠ Remove all containers, volumes, and images
	@read -p "⚠ This will destroy all containers and volumes. Continue? [y/N] " confirm && \
	  [ "$$confirm" = "y" ] || exit 1
	$(COMPOSE) down -v --remove-orphans
	docker system prune -af
