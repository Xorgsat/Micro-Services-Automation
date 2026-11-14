#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${ROOT_DIR}"
source .venv/bin/activate

TARGET="${1:-all}"
REPORT_FILE="${ROOT_DIR}/reports/html/report_${TARGET}_$(date +%s).html"
mkdir -p "${ROOT_DIR}/reports/html"

echo "=========================================================="
echo " Executing Test Suite: [ ${TARGET} ]                      "
echo "=========================================================="

case "${TARGET}" in
    unit)
        echo "[-] Running Layer 1 Unit Tests..."
        pytest tests/python/unit --html="${REPORT_FILE}" --self-contained-html
        ;;
    contract)
        echo "[-] Running Layer 2 Protobuf Contract Compatibility Tests..."
        pytest tests/python/contract --html="${REPORT_FILE}" --self-contained-html
        ;;
    service)
        echo "[-] Running Layer 1 Service-Level gRPC Tests..."
        pytest tests/python/service --html="${REPORT_FILE}" --self-contained-html
        ;;
    integration)
        echo "[-] Running Layer 3 Multi-Service Integration Tests..."
        pytest tests/python/integration -m "not destructive" --html="${REPORT_FILE}" --self-contained-html
        ;;
    e2e)
        echo "[-] Running Layer 5 Playwright Customer Journey Tests..."
        npx playwright test
        ;;
    resilience)
        echo "[-] Running Layer 4 Resilience & Fault Injection Tests (Sequential)..."
        pytest tests/python/resilience -m "resilience" -s --html="${REPORT_FILE}" --self-contained-html
        ;;
    all)
        echo "[-] Executing Complete 5-Layer Quality Gate..."
        pytest tests/python/unit tests/python/contract tests/python/service tests/python/integration --html="${REPORT_FILE}" --self-contained-html
        npx playwright test
        pytest tests/python/resilience -m "resilience" -s
        ;;
    *)
        echo "[ERROR] Unknown target '${TARGET}'. Options: unit | contract | service | integration | e2e | resilience | all"
        exit 1
        ;;
esac

echo "=========================================================="
echo " Execution Finished. HTML Report: ${REPORT_FILE}         "
echo "=========================================================="
