#!/usr/bin/env bash
# check_env.sh - Verify dependencies and .env configuration

set -euo pipefail

echo "=== PKU Learner Preflight Check ==="
echo ""

# Check tools
MISSING=()
for tool in ffmpeg ffprobe yt-dlp curl jq python3 rsync agent-browser; do
  if command -v "$tool" >/dev/null 2>&1; then
    version=$($tool --version 2>&1 | head -1 || echo "present")
    echo "✓ $tool: $version"
  else
    echo "✗ $tool: MISSING"
    MISSING+=("$tool")
  fi
done

# Check Python requests
if python3 -c "import requests" 2>/dev/null; then
  reqver=$(python3 -c "import requests; print(requests.__version__)" 2>/dev/null || echo "unknown")
  echo "✓ python requests: $reqver"
else
  echo "✗ python requests: MISSING (run: pip3 install requests)"
  MISSING+=("python-requests")
fi

echo ""

if [ ${#MISSING[@]} -gt 0 ]; then
  echo "❌ Missing dependencies: ${MISSING[*]}"
  echo "Install them before proceeding."
  exit 1
fi

# Check .env
if [ ! -f ".env" ]; then
  echo "❌ .env not found in current directory"
  echo ""
  echo "Copy .env.template from the skill directory:"
  echo "  cp ~/.factory/skills/pku-learner/.env.template .env"
  echo ""
  echo "Then fill in:"
  echo "  MIMO_BASE_URL (e.g., http://localhost:23000)"
  echo "  MIMO_API_KEY (your Bearer token)"
  echo ""
  echo "Choose delivery mode:"
  echo "  Option 1: Public-host (set MIMO_PUBLIC_BASE + MIMO_UPLOAD_CMD)"
  echo "  Option 2: Base64 (leave both unset/commented)"
  exit 1
fi

source .env

if [ -z "${MIMO_BASE_URL:-}" ] || [ -z "${MIMO_API_KEY:-}" ]; then
  echo "❌ .env incomplete: MIMO_BASE_URL and MIMO_API_KEY are required"
  exit 1
fi

echo "✓ .env found and valid"
echo "  MIMO_BASE_URL: $MIMO_BASE_URL"
echo "  MIMO_MODEL: ${MIMO_MODEL:-mimo-v2.5}"

# Detect delivery mode
if [ -n "${MIMO_PUBLIC_BASE:-}" ] && [ -n "${MIMO_UPLOAD_CMD:-}" ]; then
  echo "  Delivery mode: PUBLIC-HOST"
  echo "    Public base: $MIMO_PUBLIC_BASE"
  echo "    Upload cmd: $MIMO_UPLOAD_CMD"
  echo "    Chunk size: 800s + 60s overlap (~13min, <300MB)"
elif [ -z "${MIMO_PUBLIC_BASE:-}" ] && [ -z "${MIMO_UPLOAD_CMD:-}" ]; then
  echo "  Delivery mode: BASE64"
  echo "    Chunk size: 120s + 15s overlap (~2min, <50MB)"
  echo "    Note: ~7x more API calls than public-host mode"
else
  echo "⚠ Delivery mode INCOMPLETE"
  echo "  For public-host: set BOTH MIMO_PUBLIC_BASE and MIMO_UPLOAD_CMD"
  echo "  For base64: leave BOTH unset/commented"
fi

echo ""
echo "=== ✓ Preflight passed ==="
echo ""
echo "Next steps:"
echo "  1. Add recordings/ to .gitignore"
echo "  2. Run Phase 1 (browser capture)"
