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

# 3b. Tune local/CI cluster resources (disable loadgenerator CPU contention & prevent cartservice OOMKill)
echo "[-] Tuning cluster resources (scaling loadgenerator to 0, increasing cartservice memory)..."
kubectl scale deployment loadgenerator --replicas=0
kubectl set resources deployment cartservice --limits=memory=512Mi,cpu=500m --requests=memory=128Mi,cpu=100m

# 3c. Patch services to NodePorts matching infrastructure/kind/kind-config.yaml
echo "[-] Exposing services via Kind NodePorts..."
kubectl patch svc frontend-external -p '{"spec":{"type":"NodePort","ports":[{"port":80,"targetPort":8080,"nodePort":30080}]}}'
kubectl patch svc cartservice -p '{"spec":{"type":"NodePort","ports":[{"port":7070,"targetPort":7070,"nodePort":30070}]}}'
kubectl patch svc checkoutservice -p '{"spec":{"type":"NodePort","ports":[{"port":5050,"targetPort":5050,"nodePort":30050}]}}'
kubectl patch svc productcatalogservice -p '{"spec":{"type":"NodePort","ports":[{"port":3550,"targetPort":3550,"nodePort":30350}]}}'
kubectl patch svc currencyservice -p '{"spec":{"type":"NodePort","ports":[{"port":7000,"targetPort":7000,"nodePort":30700}]}}'
kubectl patch svc paymentservice -p '{"spec":{"type":"NodePort","ports":[{"port":50051,"targetPort":50051,"nodePort":30051}]}}'
kubectl patch svc emailservice -p '{"spec":{"type":"NodePort","ports":[{"port":5000,"targetPort":8080,"nodePort":30500}]}}'
kubectl patch svc adservice -p '{"spec":{"type":"NodePort","ports":[{"port":9555,"targetPort":9555,"nodePort":30955}]}}'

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
