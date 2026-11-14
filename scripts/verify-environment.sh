#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=========================================================="
echo " Environment Verification & Health Audit                  "
echo "=========================================================="

# 1. Cluster connectivity
if ! kubectl cluster-info > /dev/null 2>&1; then
    echo "[FAIL] Cannot reach Kubernetes cluster via kubectl."
    exit 1
fi

echo "[PASS] Kubernetes cluster is reachable."

# 2. Audit Pod Statuses
echo "[-] Auditing Pod Health:"
kubectl get pods -o custom-columns=NAME:.metadata.name,STATUS:.status.phase,RESTARTS:.status.containerStatuses[0].restartCount,READY:.status.containerStatuses[0].ready

# 3. Check for any pods in CrashLoopBackOff or Error
UNHEALTHY=$(kubectl get pods --no-headers | awk '$3 !~ /Running|Completed/ {print $1}')
if [ -n "${UNHEALTHY}" ]; then
    echo "[WARN] Found unhealthy pods: ${UNHEALTHY}"
else
    echo "[PASS] All microservice pods are in Running phase."
fi

# 4. Frontend Accessibility Check (via nodePort or direct port-forward)
echo "[-] Checking Frontend HTTP Health Endpoint:"
if curl -s -f -m 3 http://127.0.0.1:8080/_healthz > /dev/null 2>&1; then
    echo "[PASS] Frontend HTTP endpoint (http://127.0.0.1:8080/_healthz) responded with 'ok'."
else
    echo "[INFO] Direct port 8080 not responding yet. Establishing background port-forward..."
    nohup kubectl port-forward svc/frontend 8080:80 > /dev/null 2>&1 &
    sleep 2
    if curl -s -f -m 3 http://127.0.0.1:8080/_healthz > /dev/null 2>&1; then
        echo "[PASS] Frontend HTTP endpoint verified via port-forward."
    else
        echo "[WARN] Frontend HTTP endpoint did not respond. Check frontend pod logs."
    fi
fi

echo "=========================================================="
echo " Environment Audit Finished.                             "
echo "=========================================================="
