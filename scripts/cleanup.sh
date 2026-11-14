#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

CLUSTER_NAME="online-boutique-qe"

echo "=========================================================="
echo " Cleaning Up Test Environment & Cluster                   "
echo "=========================================================="

# 1. Kill any dangling port-forwards
echo "[-] Terminating active kubectl port-forwards..."
pkill -f "kubectl port-forward" || true

# 2. Check if cluster teardown is requested
if [ "${1:-}" == "--cluster" ] || [ "${1:-}" == "-c" ]; then
    echo "[-] Deleting Kind cluster '${CLUSTER_NAME}'..."
    kind delete cluster --name "${CLUSTER_NAME}" || true
else
    echo "[-] Preserving cluster. To delete cluster completely, run: ./scripts/cleanup.sh --cluster"
fi

# 3. Clean ephemeral pytest caches
echo "[-] Cleaning temporary test caches..."
find "${ROOT_DIR}" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "${ROOT_DIR}" -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true

echo "=========================================================="
echo " Cleanup Finished.                                        "
echo "=========================================================="
