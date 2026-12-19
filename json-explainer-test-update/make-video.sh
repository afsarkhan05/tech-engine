#!/bin/bash
# Usage: ./make-video.sh topics/kafka-example.json [out/kafka.mp4] [--draft]
#   --draft            half resolution + lower quality for fast previews
#   REMOTION_BROWSER   path to a Chrome/Chromium binary (optional; default: Remotion's own)
set -e
cd "$(dirname "$0")"

INPUT_JSON=${1:-topics/kafka-example.json}
NAME=$(basename "$INPUT_JSON" .json)
OUT_MP4=${2:-out/$NAME.mp4}
DRAFT=""
for a in "$@"; do [ "$a" = "--draft" ] && DRAFT="--scale=0.5 --crf=30"; done
BROWSER=""
[ -n "$REMOTION_BROWSER" ] && BROWSER="--browser-executable=$REMOTION_BROWSER --gl=swangle"

python3 pipeline.py "$INPUT_JSON"
mkdir -p out
npx remotion render src/index.ts UniversalExplainer "$OUT_MP4" --props=./build/compiled.json --concurrency=50% $DRAFT $BROWSER
[ -z "$DRAFT" ] && npx remotion still src/index.ts Thumbnail "out/${NAME}_thumbnail.png" --props=./build/compiled.json $BROWSER
echo "Video ready: $OUT_MP4   (captions: out/$NAME.srt, description: out/${NAME}_description.txt)"
