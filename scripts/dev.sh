#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="/opt/homebrew/Caskroom/miniconda/base/envs/tongyong/bin/python"

if ! command -v pnpm >/dev/null 2>&1; then
  echo "未检测到 pnpm。若你使用 Volta，请先运行：volta install pnpm"
  exit 1
fi

if [ ! -x "$PYTHON_BIN" ]; then
  echo "未找到指定 Python：$PYTHON_BIN"
  exit 1
fi

cd "$ROOT_DIR/backend"
if [ ! -d ".venv" ]; then
  "$PYTHON_BIN" -m venv .venv
fi
source .venv/bin/activate
pip install -r requirements.txt

cd "$ROOT_DIR/frontend"
pnpm install

trap 'jobs -p | xargs -r kill' EXIT

cd "$ROOT_DIR/backend"
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &

cd "$ROOT_DIR/frontend"
pnpm dev
