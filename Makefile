# Day-to-day commands for the home server. Run `make` to see them all.
STACKS := jellyfin pihole arr-stack
COMPOSE = for s in $(STACKS); do (cd stacks/$$s && docker compose $(1)) || exit 1; done

.DEFAULT_GOAL := help
.PHONY: help setup up down restart ps logs update check backup validate test lint

help: ## Show this help
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

setup: ## Preflight checks + create folders and .env files
	@scripts/setup.sh

up: ## Start every stack
	@$(call COMPOSE,up -d)

down: ## Stop every stack
	@$(call COMPOSE,down)

restart: ## Restart every stack
	@$(call COMPOSE,restart)

ps: ## List containers and their state
	@docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'

logs: ## Follow one app's log: make logs s=gluetun
	@docker logs -f --tail 100 $(s)

update: ## Pull new images, recreate changed containers, prune old images
	@$(call COMPOSE,pull -q)
	@$(call COMPOSE,up -d)
	@docker image prune -f

check: ## Run the health checks
	@if command -v homelab-doctor >/dev/null; then homelab-doctor; else PYTHONPATH=doctor/src python3 -m homelab_doctor; fi

backup: ## Back up all app config to ~/homeserver-backups
	@scripts/backup.sh

validate: ## Validate compose files (uses .env.example when .env is missing)
	@for s in $(STACKS); do \
	  env=stacks/$$s/.env; [ -f $$env ] || env=stacks/$$s/.env.example; \
	  WIREGUARD_PRIVATE_KEY=$${WIREGUARD_PRIVATE_KEY:-ci-placeholder} \
	  docker compose --project-directory stacks/$$s --env-file $$env config -q && echo "✓ $$s"; \
	done

test: ## Run the health-check tool's tests
	@cd doctor && python3 -m pytest -q

lint: ## Lint Python and shell scripts
	@cd doctor && ruff check . && ruff format --check .
	@shellcheck scripts/*.sh
