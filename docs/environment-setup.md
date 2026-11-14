# Environment Setup & Reproducibility Guide

## 1. Environment Tiers

The framework provides three reproducible environment tiers:

| Tier | Purpose | Components | Command |
|---|---|---|---|
| **Tier A: Fast Local Validation** | Static checks, protobuf contracts, unit tests | Python 3.9+, Node.js 18+ | `make test-unit && make test-contract` |
| **Tier B: Local Kubernetes Cluster** | Live microservices, gRPC tests, E2E browser flows | Docker, Kind, Online Boutique pods | `make env-up && make test-integration` |
| **Tier C: Full Resilience & Chaos** | Fault injection, pod disruption, latency | Tier B + Kubernetes API | `make test-resilience` |

---

## 2. Prerequisites
1. **Docker Desktop / Colima / Docker Engine:** Running with at least 4 CPUs and 6GB RAM.
2. **Kind CLI:** `kind` v0.20+ (`brew install kind` or via package manager).
3. **Kubectl CLI:** `kubectl` v1.28+ (`brew install kubernetes-cli`).
4. **Python:** Python 3.9+ with `venv`.
5. **Node.js:** Node.js v18+ with `npm`.

---

## 3. Rapid Local Bootstrap

```bash
# 1. Clone repository
git clone https://github.com/satyam/microservices-quality-engineering.git
cd microservices-quality-engineering

# 2. Run automated bootstrap (sets up Python venv, compiles protos, installs Playwright)
./scripts/bootstrap.sh

# 3. Create Kind cluster and deploy Online Boutique
./scripts/deploy.sh

# 4. Verify cluster and application readiness
./scripts/verify-environment.sh

# 5. Run complete test suite
./scripts/run-tests.sh all

# 6. Teardown environment
./scripts/cleanup.sh
```
