# ADR-004: Fault Injection & Resilience Testing Strategy

## Status
Accepted

## Context
Validating a distributed system requires testing its behavior under failure: service unavailability, network latency, pod crashes, and storage outages. Heavyweight chaos engineering tools such as Chaos Mesh or LitmusChaos require privileged daemonsets, kernel modules (eBPF), or custom resource definitions (CRDs) that may not be supported or allowed in lightweight local or restricted CI environments.

## Options Considered
1. **Third-party Chaos Operators (Chaos Mesh / Litmus):** Installing CRDs and operators into the test cluster.
2. **Istio Service Mesh Fault Injection:** Deploying Istio sidecars and using `VirtualService` HTTP/gRPC fault injection rules (abort, delay).
3. **Targeted Kubernetes Native Orchestration + Toxiproxy/Network Policies:** 
   - Using official Kubernetes APIs (pod eviction, deployment scaling, label alteration) for crash and partition testing.
   - Using controlled network proxying or traffic filters for sub-second latency and connection reset injection.

## Decision
We adopt **Option 3 (Targeted Kubernetes Native Orchestration & Proxy Simulation)**:
1. Native failure modes (pod crashes, replica zeroing, Redis unavailability, graceful recovery) are orchestrated programmatically via the Python Kubernetes API.
2. Simulated failure modes (network latency, slow responses, connection aborts) are executed via isolated network proxies or lightweight gRPC interceptor simulations clearly labeled as **Simulations**.
3. Every resilience scenario implements an immutable 9-step execution lifecycle:
   - Pre-check -> Baseline -> Fault Injection -> Traffic -> Validation -> Diagnostics -> Removal -> Recovery Validation -> State Cleanup.
4. Resilience tests are strictly non-destructive by default: timeouts and safeguards guarantee that services are restored even if an assertion fails midway.

## Consequences & Trade-offs
- **Positive:** Zero external complex operator dependencies. Portable to any standard Kubernetes cluster (Kind, Minikube, GKE, EKS) with standard `kubectl` / RBAC credentials.
- **Negative:** Deep kernel-level packet loss requires network policy or proxy intervention rather than raw iptables manipulation.
