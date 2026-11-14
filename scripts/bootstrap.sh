#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${ROOT_DIR}"

echo "=========================================================="
echo " Bootstrapping Microservices Quality Engineering Framework "
echo "=========================================================="

# 1. Python virtual environment setup
if [ ! -d ".venv" ]; then
    echo "[-] Creating Python virtual environment in .venv..."
    python3 -m venv .venv
fi

echo "[-] Activating virtual environment..."
source .venv/bin/activate

echo "[-] Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# 2. Compile Protocol Buffers into Python gRPC stubs
echo "[-] Compiling Protocol Buffers from contracts/protobuf..."
mkdir -p framework/python/grpc/grpc/health/v1
python -m grpc_tools.protoc \
    -I contracts/protobuf \
    -I contracts/protobuf/grpc/health/v1 \
    --python_out=framework/python/grpc \
    --grpc_python_out=framework/python/grpc \
    contracts/protobuf/demo.proto \
    contracts/protobuf/grpc/health/v1/health.proto

# Create package init files if needed
touch framework/python/grpc/__init__.py
touch framework/python/grpc/grpc/__init__.py
touch framework/python/grpc/grpc/health/__init__.py
touch framework/python/grpc/grpc/health/v1/__init__.py

# 3. Node.js & Playwright setup
if command -v npm &> /dev/null; then
    echo "[-] Installing Node.js dependencies..."
    npm install
    echo "[-] Installing Playwright browser binaries..."
    npx playwright install chromium
else
    echo "[!] npm not found. Skipping Playwright browser installation."
fi

# 4. Create artifact and report directories
mkdir -p reports/diagnostics reports/playwright reports/html
touch reports/.gitkeep

echo "=========================================================="
echo " Bootstrap Complete! Framework is ready for execution.   "
echo "=========================================================="
