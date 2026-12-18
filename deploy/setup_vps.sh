#!/usr/bin/env bash
# One-command VPS installer for Ubuntu 26.04 (srv2145011.hstgr.cloud / 2.25.0.157)
# Installs: Docker + Compose, Node.js 22 + OpenClaw, and launches Business Growth OS + HTTPS Caddy.
set -euo pipefail

APP_DIR="/opt/spg-business-growth"

echo "=== 1. Checking current VPS services & resources ==="
free -h
df -h /
ss -tulpn | grep -E ':80|:443|:8790' || true

echo "=== 2. Installing Docker & Compose (if missing) ==="
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  systemctl enable --now docker
fi

echo "=== 3. Installing Node.js 22 & OpenClaw (if missing) ==="
if ! command -v node >/dev/null 2>&1; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y nodejs
fi
if ! command -v openclaw >/dev/null 2>&1; then
  npm install -g openclaw@latest
fi

echo "=== 4. Preparing $APP_DIR ==="
mkdir -p "$APP_DIR"
cd "$APP_DIR"
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "Created .env from .env.example — edit $APP_DIR/.env with your OPENAI_API_KEY & tokens!"
fi

echo "=== 5. Launching Business Growth Web App + Scheduler + HTTPS (Caddy) ==="
docker compose -f deploy/docker-compose.yml up -d --build

echo ""
echo "=========================================================="
echo "READY!"
echo "  Web App:  https://growth.predictim-globe.com"
echo "  OpenClaw: Run 'openclaw onboard' to pair Telegram & OpenAI"
echo "=========================================================="
