.PHONY: up down reset logs ps psql test lint check-sources smoke tf-init tf-up tf-down

up:
	docker compose up -d --build
	@echo "Carte : http://localhost:8080"

down:
	docker compose down

reset:
	docker compose down -v

logs:
	docker compose logs -f --tail=50 producer consumer api

ps:
	docker compose ps

psql:
	docker compose exec db psql -U nordlive -d nordlive

test:
	cd services/producer && python -m pytest -q
	cd services/consumer && python -m pytest -q
	cd services/api && python -m pytest -q
	cd services/jobs && python -m pytest -q

lint:
	ruff check .

check-sources:
	python3 scripts/check_sources.py

smoke:
	scripts/smoke_test.sh

TF = terraform -chdir=infra/terraform

tf-init:
	$(TF) init

# Deux passes : le cluster d'abord, le reste ensuite (les providers lisent son kubeconfig).
tf-up:
	$(TF) apply -target=module.cluster
	$(TF) apply

tf-down:
	$(TF) destroy
