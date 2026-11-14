# Distributed Resilience Engineering & Chaos Architecture

## 1. Resilience Testing Objectives

Distributed systems do not fail predictably; they fail partially, intermittently, and with cascading effects. The objective of Layer 4 Resilience Testing is to evaluate:
1. **Graceful Degradation:** Does failure of non-critical services (adservice, recommendationservice) leave core e-commerce journeys functional?
2. **Failure Containment:** Does failure of a downstream dependency (paymentservice, shippingservice) fail safely without false-positive order generation?
3. **Recovery & MTTR:** When a terminated pod or severed network connection is restored, how quickly does the system return to `SERVING` health?
4. **Timeout & Resource Leaks:** Do long-running or stalled RPC calls release socket connections and threads promptly?

---

## 2. Test Execution Lifecycle

To guarantee non-destructive execution, all resilience and fault injection tests follow an immutable 9-step lifecycle:

```
[1. Health Pre-Check] 
   └── Interrogate Kubernetes API: verify all required deployments have 1/1 ready replicas.
[2. Establish Baseline] 
   └── Execute baseline gRPC health checks and sample request; record baseline latency.
[3. Inject Controlled Fault] 
   └── Scale deployment to 0 replicas, terminate target pod, or inject proxy latency.
[4. Drive Test Traffic] 
   └── Execute target workflow (e.g., checkout or cart addition).
[5. Assert Behavior] 
   └── Validate expected error code (e.g., Unavailable, Internal) and graceful frontend fallback.
[6. Capture Telemetry] 
   └── Record container logs, trace context, and Kubernetes pod events.
[7. Remove Fault] 
   └── Restore deployment replicas to 1 or remove network proxy.
[8. Validate Recovery] 
   └── Poll health probe until SERVING; measure Mean Time To Recovery (MTTR).
[9. State Cleanup] 
   └── Purge temporary test carts and verify zero cluster drift.
```

---

## 3. Resilience Scenarios Catalog

| Scenario ID | Target Component | Fault Mechanism | Expected Behavior | Category |
|---|---|---|---|---|
| **RES-01** | `redis-cart` | Pod termination / restart | `cartservice` fails with `FailedPrecondition`; recovers on Redis reconnect | Native |
| **RES-02** | `paymentservice` | Scale to 0 replicas | `checkoutservice.PlaceOrder` fails safely; no order confirmed | Native |
| **RES-03** | `shippingservice` | Scale to 0 replicas | `checkoutservice.PlaceOrder` fails with `Unavailable`; card charged (defect documented) | Native |
| **RES-04** | `adservice` | Scale to 0 replicas | Frontend home page returns HTTP 200; ad banner omitted | Native Fallback |
| **RES-05** | `recommendationservice` | Scale to 0 replicas | Product details page returns HTTP 200; recommendations omitted | Native Fallback |
| **RES-06** | `currencyservice` | Artificial Latency (500ms) | Latency propagation across frontend and checkout; timeout handling | Simulation |
| **RES-07** | `cartservice` | Pod restart under active traffic | Temporary gRPC `Unavailable` followed by sub-10s recovery | Native Recovery |

---

## 4. Safety Guardrails & Cleanup
- Tests use `try...finally` blocks and pytest fixtures to guarantee that replica scaling or pod deletions are reverted even if an assertion throws an unexpected error.
- Destructive tests are tagged `@pytest.mark.destructive` and excluded from normal parallel test runs.
