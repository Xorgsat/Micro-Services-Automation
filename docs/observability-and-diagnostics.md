# Observability, Distributed Tracing & Diagnostics Architecture

## 1. Diagnostics Harvest Engine

When a distributed transaction spans 5 microservices across multiple pods, an error returned to the caller (`HTTP 500` or `gRPC StatusCode.INTERNAL`) contains zero diagnostic details regarding the root cause. 

The framework implements an automated **Diagnostics Harvest Engine** (`framework/python/diagnostics/collector.py`) hooked into `pytest_runtest_makereport`. Whenever any test fails:
1. It extracts the `test_execution_id` and test metadata.
2. It queries the Kubernetes API for:
   - Pod readiness and container restart counts for all relevant services.
   - Recent cluster events (`kubectl get events`) within the test execution timeframe.
3. It streams recent container logs from upstream and downstream services.
4. It formats the captured data into a unified **Failure Diagnostic Card**.

---

## 2. Distributed Tracing Realities & Correlation

### 2.1 Upstream Tracing Assessment
- Upstream Go services (`frontend`, `checkoutservice`) initialize OpenTelemetry Go SDK (`go.opentelemetry.io/otel`) when `COLLECTOR_SERVICE_ADDR` is configured.
- Upstream Python services (`emailservice`, `recommendationservice`) implement OpenTelemetry server instrumentation.
- `shippingservice` and `adservice` upstream source code explicitly contain TODOs (`// TODO(arbrown) Implement OpenTelemetry tracing`).
- *Engineering Decision:* We do not fabricate complete distributed trace graphs where upstream services lack instrumentation. Instead, we propagate `X-Test-Execution-ID` and standard W3C `traceparent` headers at the test harness level, capture trace IDs from supporting services, and document instrumentation gaps transparently.

---

## 3. Sample Failure Diagnostic Card

```
================================================================================
                    DISTRIBUTED FAILURE DIAGNOSTIC CARD                         
================================================================================
Test Name:          tests/python/integration/checkout/test_checkout_payment_failures.py
Execution ID:       qe-run-9f8e7d6c-20261114-1234
Timestamp:          2026-11-14T21:20:00Z
Failure Layer:      Layer 3: Multi-Service Integration
Workflow Chain:     frontend -> checkoutservice -> paymentservice

Summary:
    Expected StatusCode.INTERNAL with error message 'Credit card info is invalid'
    Actual: StatusCode.INTERNAL with message 'failed to charge card: ...'

Downstream Pod Health:
    paymentservice-7c98f8b8-x7z2: Running (Restarts: 0, Ready: True)
    checkoutservice-6b74f5-m9k1:  Running (Restarts: 0, Ready: True)

Relevant Container Logs:
[paymentservice] {"severity":"info","message":"Transaction rejected: invalid credit card"}
[checkoutservice] [PlaceOrder] failed to charge card: Credit card info is invalid

Trace Identifiers:
    Trace ID:       4bf92f3577b34da6a3ce929d0e0e4736
    Span ID:        00f067aa0ba902b7

Artifacts:
    Screenshot:     N/A (API Test)
    Kubernetes Log: reports/diagnostics/qe-run-9f8e7d6c-20261114-1234.log
================================================================================
```
