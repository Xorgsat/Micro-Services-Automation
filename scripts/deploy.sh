#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

CLUSTER_NAME="online-boutique-qe"

echo "=========================================================="
echo " Deploying Google Online Boutique on Local Kind Cluster   "
echo "=========================================================="

# 1. Verify Docker daemon
if ! docker info > /dev/null 2>&1; then
    echo "[ERROR] Docker is not running. Please start Docker and retry."
    exit 1
fi

# 2. Check / Create Kind cluster
if kind get clusters 2>/dev/null | grep -q "^${CLUSTER_NAME}$"; then
    echo "[-] Kind cluster '${CLUSTER_NAME}' is already running."
else
    echo "[-] Creating Kind cluster '${CLUSTER_NAME}'..."
    kind create cluster --name "${CLUSTER_NAME}" --config "${ROOT_DIR}/infrastructure/kind/kind-config.yaml" --wait 90s
fi

kubectl cluster-info --context "kind-${CLUSTER_NAME}"

# 3. Apply manifests
echo "[-] Deploying Online Boutique microservices..."
kubectl apply -f "${ROOT_DIR}/infrastructure/kubernetes/all-services.yaml"

# 4. Wait for critical deployments to be ready
echo "[-] Waiting for deployments to become Ready (timeout 300s)..."
DEPLOYMENTS=(
    "redis-cart"
    "cartservice"
    "currencyservice"
    "productcatalogservice"
    "paymentservice"
    "shippingservice"
    "emailservice"
    "checkoutservice"
    "recommendationservice"
    "adservice"
    "frontend"
)

for dep in "${DEPLOYMENTS[@]}"; do
    echo "    Waiting for deployment: ${dep}..."
    kubectl rollout status "deployment/${dep}" --timeout=300s
done

echo "=========================================================="
echo " Deployment Successfully Completed!                      "
echo " All 11 microservices + Redis are SERVING.                "
echo "=========================================================="
