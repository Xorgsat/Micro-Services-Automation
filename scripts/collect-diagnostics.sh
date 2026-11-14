#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

DIAG_DIR="${ROOT_DIR}/reports/diagnostics"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RUN_DIR="${DIAG_DIR}/${TIMESTAMP}"

mkdir -p "${RUN_DIR}"

echo "=========================================================="
echo " Collecting Distributed Diagnostics into ${RUN_DIR}      "
echo "=========================================================="

# 1. Cluster events
echo "[-] Capturing recent cluster events..."
kubectl get events --sort-by='.lastTimestamp' > "${RUN_DIR}/cluster_events.log" 2>&1 || true

# 2. Pod status snapshot
echo "[-] Capturing pod and service snapshots..."
kubectl get pods,svc,deployments -o wide > "${RUN_DIR}/workloads_snapshot.txt" 2>&1 || true

# 3. Stream recent logs for each pod
echo "[-] Harvesting logs from microservice pods..."
for pod in $(kubectl get pods -o jsonpath='{.items[*].metadata.name}'); do
    kubectl logs "${pod}" --tail=200 > "${RUN_DIR}/${pod}.log" 2>&1 || true
done

echo "=========================================================="
echo " Diagnostics Harvest Complete!                            "
echo " Harvested artifacts stored in: ${RUN_DIR}                "
echo "=========================================================="
