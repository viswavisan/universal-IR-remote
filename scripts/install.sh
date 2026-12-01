#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/viswa-0991/universal-IR-remote.git"
APP_DIR="${APP_DIR:-/home/opc/universal-IR-remote}"
SERVICE_NAME="universal-ir-remote.service"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}"

# 1. Clone repository if missing, or pull latest changes if already cloned
if [ -d "${APP_DIR}/.git" ]; then
  echo "Repository already exists at ${APP_DIR}. Pulling latest changes..."
  git -C "${APP_DIR}" pull origin main
elif [ -d "${APP_DIR}" ]; then
  echo "Error: ${APP_DIR} already exists but is not a git repository." >&2
  exit 1
else
  echo "Cloning repository into ${APP_DIR}..."
  git clone "${REPO_URL}" "${APP_DIR}"
fi

cd "${APP_DIR}"

# 2. Create virtual environment if missing and install dependencies
PYTHON_BIN="$(command -v python3 || command -v python || true)"
if [ -z "${PYTHON_BIN}" ]; then
  echo "Error: python3/python not found in PATH." >&2
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "Creating Python virtual environment..."
  "${PYTHON_BIN}" -m venv .venv
else
  echo "Virtual environment already exists at ${APP_DIR}/.venv."
fi

# shellcheck disable=SC1091
source .venv/bin/activate
pip install -r requirements.txt

SOURCE_SERVICE="${APP_DIR}/scripts/universal-ir-remote.service"

# 3. Copy remote.service to systemd (overwrite if already exists)

sudo cp -f "${SOURCE_SERVICE}" "${SERVICE_FILE}"

# 4. Reload systemd, enable service, and start or restart cleanly
sudo systemctl daemon-reload
sudo systemctl enable "${SERVICE_NAME}"
if sudo systemctl is-active --quiet "${SERVICE_NAME}"; then
  echo "Restarting ${SERVICE_NAME}..."
  sudo systemctl restart "${SERVICE_NAME}"
else
  echo "Starting ${SERVICE_NAME}..."
  sudo systemctl start "${SERVICE_NAME}"
fi

sudo systemctl status "${SERVICE_NAME}" --no-pager