IMAGE ?= $(notdir $(CURDIR)):dev

.PHONY: help init check dev build smoke hooks

help: ## Affiche cette aide
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-8s %s\n", $$1, $$2}'

init: ## Initialise l'app : make init NAME=mon-app
	./scripts/init-app.sh $(NAME)

check: ## Conformité plateforme + lint (comme la CI)
	python3 scripts/check_platform.py
	docker compose -f compose.yaml config --quiet
	docker run --rm -i hadolint/hadolint < Dockerfile
	@command -v shellcheck >/dev/null && shellcheck scripts/*.sh || echo "shellcheck absent, ignoré"

build: ## Construit l'image locale
	docker build -t $(IMAGE) .

smoke: build ## Test de fumée de l'image
	./scripts/smoke-test.sh $(IMAGE)

dev: ## Lance l'app en local sur :8080
	docker compose -f compose.yaml -f compose.dev.yaml up --build

hooks: ## Installe les hooks pre-commit
	pip install pre-commit && pre-commit install
