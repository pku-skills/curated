#!/usr/bin/env bash
# download.sh - Download videos via yt-dlp with HLS + AES-128 support
# Usage: download.sh <manifest.tsv> <cookies.txt> <output-dir>

set -euo pipefail

MANIFEST="${1:?Usage: download.sh <manifest.tsv> <cookies.txt> <output-dir>}"
COOKIES="${2:?Usage: download.sh <manifest.tsv> <cookies.txt> <output-dir>}"
OUTDIR="${3:?Usage: download.sh <manifest.tsv> <cookies.txt> <output-dir>}"

mkdir -p "$OUTDIR"

echo "=== Downloading PKU course recordings ==="
echo "Manifest: $MANIFEST"
echo "Cookies: $COOKIES"
echo "Output: $OUTDIR"
echo ""

total=$(wc -l < "$MANIFEST")
current=0

while IFS=$'\t' read -r lesson_id date m3u8_url; do
  current=$((current + 1))
  outfile="$OUTDIR/lesson-$(printf "%02d" "$current")-$date.mp4"
  
  if [ -f "$outfile" ]; then
    echo "[$current/$total] SKIP $outfile (exists)"
    continue
  fi
  
  echo "[$current/$total] Downloading $outfile"
  yt-dlp \
    --cookies "$COOKIES" \
    --hls-prefer-native \
    --no-progress \
    --quiet \
    -o "$outfile" \
    "$m3u8_url" || {
      echo "  ERROR: Download failed for $m3u8_url"
      continue
    }
  
  size=$(du -h "$outfile" | cut -f1)
  duration=$(ffprobe -v quiet -show_entries format=duration -of csv=p=0 "$outfile" 2>/dev/null | awk '{print int($1/60)":"int($1%60)}')
  echo "  Done: $size, duration $duration"
done < "$MANIFEST"

echo ""
echo "=== Download complete ==="
ls -lh "$OUTDIR"/*.mp4 2>/dev/null | wc -l | xargs echo "Total videos:"
