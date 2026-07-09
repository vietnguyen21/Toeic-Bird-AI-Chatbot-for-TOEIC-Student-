#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
docker compose build
docker compose up -d
echo "All services started. Run 'docker compose logs -f' to follow logs."
