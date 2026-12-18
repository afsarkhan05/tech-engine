#!/bin/bash
set -e

INPUT_JSON=${1:-topics/kafka-example.json}
OUT_MP4=${2:-out/kafka.mp4}

python3 pipeline.py "$INPUT_JSON"
npx remotion render src/index.ts UniversalExplainer "$OUT_MP4" --props=./build/compiled.json --concurrency=50%
echo "✅ Video ready at: $OUT_MP4"
