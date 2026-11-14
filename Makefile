.PHONY: help setup env-up env-verify env-down test-unit test-contract test-service test-integration test-e2e test-resilience test-all clean

help:
	@echo "Microservices Quality Engineering Commands:"
	@echo "  make setup            - Setup venv, install Python/Node dependencies, compile protos"
	@echo "  make env-up           - Start Kind cluster and deploy Online Boutique microservices"
	@echo "  make env-verify       - Check cluster readiness and service health"
	@echo "  make env-down         - Stop Kind cluster"
	@echo "  make test-unit        - Run framework unit tests"
	@echo "  make test-contract    - Run protobuf contract compatibility checks"
	@echo "  make test-service     - Run direct gRPC service tests (Layer 1)"
	@echo "  make test-integration - Run multi-service integration tests (Layer 3)"
	@echo "  make test-e2e         - Run Playwright browser tests (Layer 5)"
	@echo "  make test-resilience  - Run fault injection & resilience tests (Layer 4)"
	@echo "  make test-all         - Run all test suites"
	@echo "  make clean            - Remove test caches and reports"

setup:
	@./scripts/bootstrap.sh

env-up:
	@./scripts/deploy.sh

env-verify:
	@./scripts/verify-environment.sh

env-down:
	@./scripts/cleanup.sh --cluster

test-unit:
	@./scripts/run-tests.sh unit

test-contract:
	@./scripts/run-tests.sh contract

test-service:
	@./scripts/run-tests.sh service

test-integration:
	@./scripts/run-tests.sh integration

test-e2e:
	@./scripts/run-tests.sh e2e

test-resilience:
	@./scripts/run-tests.sh resilience

test-all:
	@./scripts/run-tests.sh all

clean:
	@./scripts/cleanup.sh
