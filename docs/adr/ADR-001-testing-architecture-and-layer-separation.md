# ADR-001: Testing Architecture and Layer Separation

## Status
Accepted

## Context
Google Online Boutique is a cloud-native microservices architecture composed of 11 independently deployed polyglot services communicating primarily via gRPC, with an edge HTTP frontend. A common failure in QA engineering is treating such distributed systems either as a monolith (relying solely on end-to-end browser automation) or treating them purely as isolated unit tests without validating real distributed interactions. 

Treating all validation as end-to-end browser testing results in slow execution, brittle tests, poor failure localization, and high infrastructure costs. Conversely, relying solely on mocks or unit tests masks runtime serialization mismatches, network failure modes, partial failure non-compensation, and state desynchronization.

## Options Considered
1. **Monolithic E2E UI Automation (Playwright Only):** Driving all test cases through the frontend web browser.
2. **Contract Testing Alone (Pact/Protobuf Only):** Validating schemas statically without live integration.
3. **Five-Layer Distributed Testing Strategy:** Strict separation across:
   - Layer 1: Direct Service-Level Testing (pytest + generated gRPC stubs)
   - Layer 2: Contract & Interface Compatibility (Protobuf descriptor checks & breaking change detection)
   - Layer 3: Multi-Service Integration Testing (Real inter-service RPC chains and state verification)
   - Layer 4: Resilience & Fault Injection (Controlled pod outages, latency, timeout validation, recovery)
   - Layer 5: End-to-End Validation (Playwright TypeScript for critical customer journeys, with cross-layer API state validation)

## Decision
We adopt **Option 3: Five-Layer Distributed Testing Strategy**.
- Python with `pytest` is chosen as the primary testing harness for Layers 1 to 4 because of its superior gRPC client libraries, low invocation overhead, rich fixture model, native asyncio/threading support for concurrency testing, and rich Kubernetes client ecosystem.
- TypeScript with `Playwright` is strictly limited to Layer 5 (browser-based customer journeys). Browser automation tests must be decoupled from the Python suite and focused strictly on user experience, client-side rendering, and UI/API state consistency.

## Consequences & Trade-offs
- **Positive:** Clear failure localization. If a currency conversion edge case fails, Layer 1 catches it in milliseconds. If checkout fails due to a breaking proto change, Layer 2 catches it during static analysis. Layer 5 remains fast, small, and stable.
- **Negative:** Requires maintaining two test runners (`pytest` and `playwright`). Requires test engineers to understand both gRPC Protocol Buffer internals and web UI behaviors.
