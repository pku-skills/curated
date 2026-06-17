#!/usr/bin/env bash
# upload.sh - Host-agnostic upload via MIMO_UPLOAD_CMD
# Usage: upload.sh <local-file> <relative-dest-path>
# Example: upload.sh ./segments/lesson-01/part000.mp4 infosec/lesson-01/part000.mp4

set -euo pipefail

SRC="${1:?Usage: upload.sh <local-file> <relative-dest-path>}"
DST="${2:?Usage: upload.sh <local-file> <relative-dest-path>}"

if [ ! -f .env ]; then
  echo "ERROR: .env not found"
  exit 1
fi

source .env

if [ -z "${MIMO_UPLOAD_CMD:-}" ]; then
  echo "ERROR: MIMO_UPLOAD_CMD not set in .env"
  exit 1
fi

# Replace placeholders
cmd="${MIMO_UPLOAD_CMD//\{src\}/$SRC}"
cmd="${cmd//\{dst\}/$DST}"

echo "Uploading: $SRC -> $DST"
eval "$cmd"
