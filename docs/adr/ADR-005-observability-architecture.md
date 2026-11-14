# ADR-005: Observability and Distributed Diagnostics Architecture

## Status
Accepted

## Context
When an end-to-end distributed transaction fails (e.g. checkout fails with HTTP 500), traditional test runners simply output an assertion error or HTTP status code. In microservices, the root cause may lie 3 hops downstream (e.g., `frontend` -> `checkoutservice` -> `paymentservice` -> invalid credit card expiration date). Without distributed diagnostic collection, root-cause analysis requires manually sifting through logs across 11 different pods.

## Options Considered
1. **No Observability (Rely only on pytest stdout / Playwright error):** Minimalist approach.
2. **Full Enterprise Observability Stack (Prometheus + Grafana + Tempo + Loki + OpenTelemetry Collector):** Comprehensive but consumes significant CPU and memory (~4GB extra), leading to resource starvation on local dev machines.
3. **Targeted Diagnostic Harvesting with OpenTelemetry Compatibility:** 
   - Deploying an OpenTelemetry Collector with in-memory / file export or Jaeger in the cluster.
   - Attaching test-generated correlation IDs (`X-Test-Execution-ID`).
   - Implementing an automatic Pytest failure hook that interrogates Kubernetes pod logs, recent Kubernetes events, trace spans, and Playwright artifacts, generating a consolidated **Failure Diagnostic Card**.

## Decision
We adopt **Option 3 (Targeted Diagnostic Harvesting with OpenTelemetry Compatibility)**:
1. Every test run generates a unique execution ID (e.g., `qe-run-<uuid>`).
2. On any test failure, the framework's diagnostic engine automatically queries:
   - Pod health and restart counts for all services involved in the workflow.
   - Kubernetes cluster events (e.g., OOMKilled, Evicted, BackOff).
   - Relevant log entries from upstream and downstream containers within the test execution time window.
   - OpenTelemetry Trace IDs where propagated.
   - Playwright screenshots, network har, and traces for UI tests.
3. We explicitly acknowledge and document upstream tracing limitations (e.g., services with unimplemented OTel tracing stubs).

## Consequences & Trade-offs
- **Positive:** Instantly pinpoints the exact service and code line responsible for a distributed failure without manual log grepping. Minimal overhead.
- **Negative:** Diagnostics collection adds ~1-2 seconds after a test failure to query the Kubernetes API and aggregate log streams.
