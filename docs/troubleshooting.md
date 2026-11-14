# Troubleshooting & Diagnostic Guide

## 1. Common Issues and Resolutions

### Issue 1: Kind Cluster Pods Pending (ImagePullBackOff)
- **Symptom:** `kubectl get pods` shows pods stuck in `ContainerCreating` or `ImagePullBackOff`.
- **Cause:** Docker resource constraints or Docker daemon network timeout when pulling images from `us-central1-docker.pkg.dev`.
- **Resolution:**
  1. Verify Docker memory allocation (minimum 6GB recommended): Docker Desktop -> Settings -> Resources -> Memory.
  2. Pre-pull images manually using `./scripts/deploy.sh --preload`.

---

### Issue 2: Port Conflict on Localhost:8080 or :7070
- **Symptom:** `deploy.sh` fails with `port is already allocated` or `bind: address already in use`.
- **Cause:** Another local service (e.g., Tomcat, Jenkins, local web server) is occupying port 8080.
- **Resolution:**
  1. Identify the offending process: `lsof -i :8080`.
  2. Stop the conflicting process or modify the port forwarding mapping in `infrastructure/kind/kind-config.yaml`.

---

### Issue 3: gRPC Status `UNAVAILABLE` During Integration Tests
- **Symptom:** `grpc._channel._InactiveRpcError: StatusCode.UNAVAILABLE, "failed to connect to all addresses"`.
- **Cause:** Port forward has died or target service pod restarted.
- **Resolution:**
  1. Check pod status: `kubectl get pods -l app=frontend`.
  2. Re-establish port forwards: `./scripts/verify-environment.sh --reconnect`.

---

### Issue 4: Playwright Browser Architecture Mismatch on macOS Apple Silicon
- **Symptom:** Playwright throws `browserType.launch: Executable doesn't exist at ...`.
- **Resolution:**
  Run `npx playwright install chromium` to install the native ARM64 Chromium binary.
