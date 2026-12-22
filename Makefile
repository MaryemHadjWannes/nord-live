.PHONY: up down reset logs ps psql test lint check-sources smoke tf-init tf-up tf-down k8s-build k8s-load k8s-deploy k8s-url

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

# --- Kubernetes local : images construites ici, chargées dans kind, puis chart Helm ---
SERVICES = producer consumer api jobs web
CLUSTER  = nord-live
KUBECONFIG_FILE ?= $(HOME)/.kube/nord-live.config

k8s-build:
	for s in $(SERVICES); do docker build -t local/nord-live-$$s:dev services/$$s; done

k8s-load: k8s-build
	for s in $(SERVICES); do kind load docker-image local/nord-live-$$s:dev --name $(CLUSTER); done

k8s-deploy: k8s-load
	KUBECONFIG=$(KUBECONFIG_FILE) helm upgrade --install nord-live charts/nord-live -n apps \
		--set image.registry=local --set image.tag=dev --set image.pullPolicy=Never

k8s-url:
	@echo http://nord-live.localtest.me:8080
