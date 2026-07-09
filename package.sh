#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
OUTPUT="multi-llm-deploy.tar.gz"

echo "==> Packaging source code for deployment..."
tar czf "$OUTPUT" \
  --exclude='node_modules' \
  --exclude='.next' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='venv' \
  --exclude='.venv' \
  --exclude='data' \
  --exclude='*.tar.gz' \
  .env.example \
  docker-compose.yml \
  nginx.conf \
  init_database.sql \
  deploy.sh \
  package.sh \
  backend/ \
  frontend/package.json \
  frontend/package-lock.json \
  frontend/tsconfig.json \
  frontend/next-env.d.ts \
  frontend/Dockerfile \
  frontend/tailwind.config.ts \
  frontend/postcss.config.js \
  frontend/public/ \
  frontend/icons/ \
  frontend/app/ \
  frontend/lib/ \
  frontend/components/

echo "Done: $OUTPUT ($(du -h "$OUTPUT" | cut -f1))"
echo ""
echo "=== Deploy instructions ==="
echo "1. SCP to server:"
echo "   scp $OUTPUT ubuntu@<server-ip>:/home/ubuntu/"
echo ""
echo "2. SSH and deploy:"
echo "   ssh ubuntu@<server-ip>"
echo "   mkdir -p /home/ubuntu/multi-llm"
echo "   tar xzf multi-llm-deploy.tar.gz -C /home/ubuntu/multi-llm"
echo "   cd /home/ubuntu/multi-llm"
echo "   cp .env.example .env && nano .env   # dien API keys"
echo "   ./deploy.sh"
echo ""
echo "3. Check:"
echo "   docker compose ps"
