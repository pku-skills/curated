#!/usr/bin/env bash
# segment.sh - Segment videos with overlap using ffmpeg copy mode
# Usage: segment.sh <video-dir> <output-dir>
# Reads .env for delivery mode to set chunk size

set -euo pipefail

VIDEODIR="${1:?Usage: segment.sh <video-dir> <output-dir>}"
OUTDIR="${2:?Usage: segment.sh <video-dir> <output-dir>}"

if [ -f .env ]; then
  source .env
fi

# Determine chunk size based on delivery mode
if [ -n "${MIMO_PUBLIC_BASE:-}" ] && [ -n "${MIMO_UPLOAD_CMD:-}" ]; then
  CHUNK_LEN=800
  OVERLAP=60
  echo "=== Segmenting for PUBLIC-HOST mode (800s + 60s overlap) ==="
else
  CHUNK_LEN=120
  OVERLAP=15
  echo "=== Segmenting for BASE64 mode (120s + 15s overlap) ==="
fi

STRIDE=$((CHUNK_LEN - OVERLAP))

mkdir -p "$OUTDIR"

for video in "$VIDEODIR"/*.mp4; do
  [ -e "$video" ] || continue
  
  basename=$(basename "$video" .mp4)
  lessondir="$OUTDIR/$basename"
  mkdir -p "$lessondir"
  
  duration=$(ffprobe -v quiet -show_entries format=duration -of csv=p=0 "$video")
  duration_int=$(printf "%.0f" "$duration")
  
  echo "Processing $basename (${duration_int}s)"
  
  part=0
  start=0
  while [ $start -lt $duration_int ]; do
    partfile="$lessondir/${basename}_part$(printf "%03d" $part).mp4"
    
    if [ -f "$partfile" ]; then
      echo "  SKIP part$part (exists)"
    else
      ffmpeg -nostdin -hide_banner -loglevel error \
        -ss "$start" -i "$video" -t "$CHUNK_LEN" \
        -c copy -map 0 \
        "$partfile" 2>&1 | sed 's/^/    /'
      
      size=$(du -h "$partfile" | cut -f1)
      echo "  part$(printf "%03d" $part): $size"
    fi
    
    part=$((part + 1))
    start=$((start + STRIDE))
  done
done

echo ""
echo "=== Segmentation complete ==="
find "$OUTDIR" -name "*.mp4" | wc -l | xargs echo "Total chunks:"
