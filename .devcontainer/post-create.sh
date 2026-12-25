#!/usr/bin/env bash
set -euo pipefail

# Ensure shell scripts use LF line endings (Windows checkout compatibility)
find . -maxdepth 4 -name "*.sh" -not -path "*/node_modules/*" -not -path "*/.venv/*" -exec sed -i 's/\r$//' {} +

echo "==> [TFT War Room] Setting up Python backend virtualenv..."
python3 -m venv backend/.venv
backend/.venv/bin/pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt

echo "==> [TFT War Room] Installing React frontend dependencies..."
cd frontend
npm install
cd ..

mkdir -p replays data

echo "==> [TFT War Room] Ready! Run 'make dev' to launch API (8000) + UI (5173)."