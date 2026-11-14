# Microservices Quality Engineering Framework

[![CI - Fast Quality Gate](https://github.com/GoogleCloudPlatform/microservices-demo/actions/workflows/quality-checks.yml/badge.svg)](../../actions)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Kind-326ce5.svg?logo=kubernetes&logoColor=white)](https://kind.sigs.k8s.io/)
[![gRPC](https://img.shields.io/badge/Protocol-gRPC%20%7C%20Protobuf%20v3-244c5a.svg?logo=grpc&logoColor=white)](https://grpc.io/)
[![Playwright](https://img.shields.io/badge/E2E-Playwright%20TypeScript-2EAD33.svg?logo=playwright&logoColor=white)](https://playwright.dev/)
[![pytest](https://img.shields.io/badge/Test%20Runner-pytest-0A9EDC.svg?logo=pytest&logoColor=white)](https://pytest.org/)

An advanced, production-grade distributed systems quality engineering framework demonstrating **service-level testing**, **Protobuf contract testing**, **multi-service integration**, **controlled resilience engineering & fault injection**, and **distributed diagnostics** using **Google Cloud's Online Boutique** application as the system under test.

---

## 1. Engineering Objectives

This repository demonstrates how to architect quality into a complex cloud-native distributed system rather than treating it merely as a monolithic web application:

1. **True Boundary Validation:** Direct testing of internal polyglot gRPC services (Go, C#, Node.js, Python, Java) using real generated Protocol Buffer stubs rather than synthetic HTTP abstractions.
2. **Deterministic Contract Compatibility:** Automated backward compatibility verification of Protobuf schemas, catching field tag renumbering, type mismatches, and method deletions in CI.
3. **Cross-Layer State Consistency:** Validating that end-user browser mutations synchronize accurately with backend distributed state in Redis and gRPC services.
4. **Controlled Resilience & Fault Injection:** Systematic injection of dependency outages (scaling to 0, pod termination, network partitions) and automated verification of graceful fallback and Mean Time To Recovery (MTTR).
5. **Distributed Diagnostics Harvesting:** Automated failure analysis capturing container logs, Kubernetes events, and OpenTelemetry trace context to eliminate manual log grepping.
6. **Zero-Flakiness Parallel Execution:** Session-level dynamic data partitioning ensuring multi-worker tests execute concurrently without shared state collisions.

---

## 2. System Under Test Architecture

Google Online Boutique is an 11-service cloud-native e-commerce application communicating primarily over gRPC:

```mermaid
graph TD
    User["Web Browser / Playwright E2E"] -->|HTTP:80| Frontend["frontend (Go)"]

    subgraph Core Microservices
        Frontend -->|gRPC:3550| Catalog["productcatalogservice (Go)"]
        Frontend -->|gRPC:7000| Currency["currencyservice (Node.js)"]
        Frontend -->|gRPC:7070| Cart["cartservice (C# .NET)"]
        Frontend -->|gRPC:8080| Recs["recommendationservice (Python)"]
        Frontend -->|gRPC:50051| Shipping["shippingservice (Go)"]
        Frontend -->|gRPC:5050| Checkout["checkoutservice (Go)"]
        Frontend -->|gRPC:9555| Ad["adservice (Java)"]

        Recs -->|gRPC:3550| Catalog

        Checkout -->|gRPC:7070| Cart
        Checkout -->|gRPC:3550| Catalog
        Checkout -->|gRPC:7000| Currency
        Checkout -->|gRPC:50051| Shipping
        Checkout -->|gRPC:50051| Payment["paymentservice (Node.js)"]
        Checkout -->|gRPC:5000| Email["emailservice (Python)"]
    end

    subgraph State Store
        Cart -->|TCP:6379| Redis[("redis-cart (Redis)")]
    end
```

---

## 3. Five-Layer Testing Strategy

```mermaid
flowchart TD
    subgraph Testing Strategy [5-Layer Distributed Quality Engineering Pyramid]
        L5["<b>Layer 5: End-to-End Validation</b><br/>Playwright (TypeScript)<br/>Critical Customer Journeys + UI/API Cross-Layer State Consistency"]
        L4["<b>Layer 4: Resilience & Fault Injection</b><br/>Python + Kubernetes API<br/>Pod Disruptions, Dependency Outages, Timeouts, Latency, Recovery Verification"]
        L3["<b>Layer 3: Multi-Service Integration</b><br/>Python gRPC & HTTP<br/>Live Inter-Service Transactions: Checkout Orchestration, Cart Persistence, Downstream Cascades"]
        L2["<b>Layer 2: Contract & Interface Compatibility</b><br/>Protobuf Schema Compatibility Rules<br/>Breaking Change Detection, Field Deletion, Wire Incompatibility, Schema Evolution"]
        L1["<b>Layer 1: Direct Service-Level Testing</b><br/>pytest + Generated gRPC Clients<br/>Individual RPC Method Validation, Business Rule Verification, Boundary & Edge Cases"]
    end

    L5 --- L4 --- L3 --- L2 --- L1
```

| Layer | Responsibility | Primary Tools | Execution Target |
|---|---|---|---|
| **Layer 1** | Direct Service RPC Validation | Python, pytest, grpcio | Single microservice interfaces |
| **Layer 2** | Binary Contract & Schema Evolution | Python AST, protoc | Protocol Buffer definitions |
| **Layer 3** | Live Multi-Service Chains | Python, requests, grpcio | Edge frontend & checkout orchestration |
| **Layer 4** | Resilience & Chaos Engineering | Python, Kubernetes API | Pod lifecycle, network, MTTR tracking |
| **Layer 5** | Browser Customer Journeys | TypeScript, Playwright | UI workflows & cross-layer state consistency |

---

## 4. Technology Stack

| Domain | Technology | Justification |
|---|---|---|
| **API & Service Testing** | Python 3.9+, pytest, grpcio | First-class gRPC bindings, rich fixture lifecycle, low invocation overhead |
| **Browser Automation** | TypeScript, Playwright | Fast headless execution, auto-waiting, native network interception, trace viewer |
| **Contract Verification** | Protocol Buffers v3 | Binary wire compatibility validation and AST schema evolution rules |
| **Infrastructure** | Docker, Kubernetes, Kind | 100% reproducible local Kubernetes cluster matching upstream manifests |
| **CI/CD** | GitHub Actions | 5 progressive quality gate pipelines with automated diagnostics upload |
| **Diagnostics & Telemetry**| OpenTelemetry, Kubernetes API | Automated harvesting of container logs, events, and trace IDs on test failures |

---

## 5. Verified Upstream Architectural Findings & Limitations

Direct source code inspection of upstream commit `c7cb6d5bfd6ea3aed768634ebbcb98cb7a523712` revealed critical realities:

1. **Uncompensated Checkout Failure:** In `checkoutservice/main.go`, `PaymentService.Charge()` executes before `ShippingService.ShipOrder()`. If shipping fails, checkout returns `codes.Unavailable`, **but the credit card has already been charged with no automated refund**.
2. **Ignored Cart Cleanup Errors:** `_ = cs.emptyUserCart(ctx, req.UserId)` suppresses cart emptying errors, allowing successful checkouts to leave stale cart items.
3. **Absence of RPC Retries:** Upstream services implement zero application-level gRPC retries. Any dropped request fails fast to the caller.
4. **Cart Concurrency Vulnerability:** `cartservice` does not use Redis transactions or locking; concurrent writes for the same user ID suffer from lost update races.
5. **No Persistent Order Database:** `checkoutservice` generates an in-memory UUID order ID; orders exist only ephemerally in logs and traces.

---

## 6. Repository Structure

```
microservices-quality-engineering/
├── docs/                               # Comprehensive Architectural & Strategy Documentation
│   ├── architecture-research.md        # Verified findings from upstream source code
│   ├── system-architecture.md          # In-depth architectural decomposition
│   ├── service-dependency-map.md       # Interaction and cascading failure map
│   ├── testing-strategy.md             # 5-layer quality engineering strategy
│   ├── contract-testing-strategy.md    # Protobuf schema evolution rules
│   ├── resilience-engineering.md       # Fault injection and chaos architecture
│   ├── observability-and-diagnostics.md# Telemetry and failure diagnostic cards
│   ├── test-data-management.md         # Session isolation & factory design
│   ├── environment-setup.md            # Environment setup and reproducibility
│   ├── ci-cd-design.md                 # GitHub Actions pipeline design
│   ├── risk-register.md                # Ranked failure risk matrix
│   ├── troubleshooting.md              # Common errors and remedies
│   └── adr/                            # Architecture Decision Records (ADR-001 to 006)
├── diagrams/                           # Mermaid Architecture & Sequence Diagrams
├── contracts/                          # Contract Testing Fixtures
│   ├── protobuf/                       # Canonical demo.proto definition
│   └── compatibility/                  # Mutant schemas (renumbered tags, type changes)
├── framework/python/                   # Core Reusable Quality Engineering Library
│   ├── clients/                        # High-level client adapters
│   ├── grpc/                           # Generated stubs & typed gRPC client wrapper
│   ├── api/                            # Frontend HTTP client
│   ├── contracts/                      # AST schema compatibility validator
│   ├── data/                           # Parallel-safe test data factories
│   ├── diagnostics/                    # Automated failure diagnostics harvester
│   ├── infrastructure/                 # Kubernetes API management wrapper
│   └── utils/                          # Configuration & environment loader
├── tests/
│   ├── python/                         # Pytest Suites (Layers 1 to 4)
│   │   ├── unit/                       # Framework & data factory unit tests
│   │   ├── contract/                   # Protobuf breaking change detection tests
│   │   ├── service/                    # Layer 1 direct gRPC service tests
│   │   ├── integration/                # Layer 3 multi-service integration tests
│   │   └── resilience/                 # Layer 4 fault injection & recovery tests
│   └── playwright/                     # Playwright Suite (Layer 5)
│       ├── pages/                      # Page Object Models
│       └── tests/                      # Browser customer journeys & cross-layer tests
├── infrastructure/                     # Infrastructure as Code
│   ├── kind/                           # Kind cluster configuration with port mappings
│   └── kubernetes/                     # Official Online Boutique deployment manifests
├── scripts/                            # Operational & Automation Scripts
│   ├── bootstrap.sh                    # Environment dependency installer & proto compiler
│   ├── deploy.sh                       # Kind cluster creator & workload deployer
│   ├── verify-environment.sh           # Health auditor for cluster and services
│   ├── run-tests.sh                    # Multi-tier test suite runner
│   ├── collect-diagnostics.sh          # Manual telemetry harvesting script
│   └── cleanup.sh                      # Cluster teardown & cache cleaner
├── .github/workflows/                  # GitHub Actions CI/CD Quality Gates
├── Makefile                            # Developer command runner
├── requirements.txt                    # Python dependencies
└── package.json                        # Node.js & Playwright dependencies
```

---

## 7. Quickstart & Execution Guide

### 7.1 Prerequisites
- **Docker Desktop** running with at least 4 CPUs and 6GB RAM
- **Kind CLI** (`brew install kind`)
- **Kubectl CLI** (`brew install kubernetes-cli`)
- **Python 3.9+** and **Node.js 18+**

### 7.2 Bootstrap & Fast Validation (Tier A)
```bash
# 1. Setup virtual environment, compile protos, and install Playwright
make setup

# 2. Run fast unit and contract compatibility tests (< 5 seconds)
make test-unit
make test-contract
```

### 7.3 Deploy Real Microservices to Kind (Tier B)
```bash
# 3. Create Kind cluster and deploy all 11 services + Redis
make env-up

# 4. Verify cluster and service health
make env-verify

# 5. Run live gRPC service tests (Layer 1) & Integration tests (Layer 3)
make test-service
make test-integration

# 6. Run Playwright E2E customer journeys (Layer 5)
make test-e2e
```

### 7.4 Execute Resilience & Fault Injection (Tier C)
```bash
# 7. Run controlled chaos experiments and MTTR recovery checks
make test-resilience

# 8. Teardown cluster when finished
make env-down
```

---

## 8. Distributed Diagnostics on Failure

When any distributed test fails, the framework automatically queries the Kubernetes API and running containers to output a **Failure Diagnostic Card**:

```
================================================================================
                         TEST FAILURE SUMMARY                                   
================================================================================
Test:           tests/python/integration/checkout/test_checkout_payment_failures.py
Execution ID:   qe-run-9f8e7d6c
Timestamp:      2026-11-14T21:20:00Z
Workflow:       frontend -> checkoutservice -> paymentservice

Observed:
Expected StatusCode.INTERNAL with error message 'Credit card info is invalid'

Expected:
Checkout should abort safely without returning an order confirmation.

Actual:
StatusCode.INTERNAL with message 'failed to charge card: ...'

Infrastructure State:
  - paymentservice-7c98f8b8-x7z2: Running (Ready: True, Restarts: 0)
  - checkoutservice-6b74f5-m9k1:  Running (Ready: True, Restarts: 0)

Trace ID:
NOT AVAILABLE (Tracing uninstrumented in paymentservice upstream)

Evidence:
- Pytest Assertion / Status: PASSED
- Application Logs:
[paymentservice] {"severity":"info","message":"Transaction rejected: invalid credit card"}
[checkoutservice] [PlaceOrder] failed to charge card: Credit card info is invalid
================================================================================
```

---

## 9. CI/CD Architecture & Quality Gates

The repository enforces 5 GitHub Actions pipelines:

1. **`quality-checks.yml`**: Python/TypeScript linting, static type checking, framework unit tests, fast contract validation.
2. **`contract-tests.yml`**: Automated verification of Protobuf schema changes against compatibility rules.
3. **`integration-tests.yml`**: Dynamic provisioning of a Kind cluster, full Online Boutique deployment, and execution of live gRPC integration flows.
4. **`e2e-tests.yml`**: Headless Playwright customer journeys validating UI and backend consistency.
5. **`resilience-tests.yml`**: Scheduled/manual chaos tests validating graceful fallback and MTTR.

---

## 10. License

This project is licensed under the Apache 2.0 License - see the [LICENSE](LICENSE) file for details.
