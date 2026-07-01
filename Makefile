.PHONY: bootstrap-local build-frontend up-full down-full verify-supply-chain wazuh-logtest-hints

bootstrap-local:
	python scripts/bootstrap_local_stack.py

build-frontend:
	python scripts/build_secure_frontend.py

up-full: bootstrap-local build-frontend
	docker compose --env-file .env.local -f docker-compose.yml -f docker-compose.siem.yml up -d --build

down-full:
	docker compose --env-file .env.local -f docker-compose.yml -f docker-compose.siem.yml down

verify-supply-chain:
	python scripts/verify_supply_chain.py

wazuh-logtest-hints:
	@echo 'Run inside Wazuh manager: /var/ossec/bin/wazuh-logtest'
	@echo 'Then paste JSON files from siem/wazuh/tests/*.json'
