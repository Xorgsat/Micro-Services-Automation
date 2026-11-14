# ADR-003: Kind as Canonical Local Kubernetes Environment

## Status
Accepted

## Context
Online Boutique is designed and packaged specifically for Kubernetes (`kubernetes-manifests/` and `release/kubernetes-manifests.yaml`). Upstream contains no supported `docker-compose.yaml`. Running the system under test locally requires a Kubernetes environment that:
1. Replicates production pod scheduling, service discovery (kube-dns), environment variables, and health probes.
2. Runs reliably on developer laptops (macOS Apple Silicon / Linux x86_64) and inside standard GitHub Actions CI runners.
3. Requires zero paid cloud accounts or subscriptions.

## Options Considered
1. **Ad-hoc Docker Compose:** Writing and maintaining an unofficial `docker-compose.yaml` translating all deployments and services into docker containers.
2. **Minikube:** Running a local virtual machine or Docker-based single-node cluster.
3. **Kind (Kubernetes in Docker):** Running a fast, lightweight Kubernetes cluster whose nodes are Docker containers.
4. **Google Kubernetes Engine (GKE):** Cloud-managed cluster.

## Decision
We select **Option 3: Kind (Kubernetes in Docker)**:
1. Online Boutique's official Kubernetes manifests deploy directly onto Kind without modification.
2. Kind starts in ~25 seconds and executes seamlessly inside GitHub Actions runners without nested virtualization penalties.
3. Node port forwarding in Kind allows direct host access to both the HTTP frontend (`localhost:8080`) and internal gRPC services when mapped.
4. GKE is maintained as an optional advanced environment for enterprise staging, but Kind is the primary deterministic tier.
5. Ad-hoc Docker Compose is rejected because it introduces maintenance drift and obscures real Kubernetes failure modes (e.g., pod restarts, liveness probe failures, kube-dns delays).

## Consequences & Trade-offs
- **Positive:** 100% faithful to the upstream Kubernetes architecture. Completely free, reproducible, and self-contained in CI.
- **Negative:** Requires Docker Desktop / Colima / Docker Engine running on the host machine. Consumes ~4GB of memory during full 11-service execution.
