#!/bin/bash
# Usage: ./make-video.sh <topic.json> [--draft] [--tts auto|kokoro|edge|none|recorded]
#
#   <topic.json>   required, e.g. topics/kafka-example.json
#   --draft        half resolution + lower quality for fast previews (writes <name>_draft.mp4, no thumbnail)
#   --tts X        override the topic's "tts" setting, e.g. --tts recorded to use your own voice files
#   REMOTION_BROWSER   env var: path to a Chrome/Chromium binary (optional; default: Remotion's own)
#
# Everything for one video lands in its own folder, out/<name>/:
#   <name>.mp4   <name>.srt   <name>_description.txt   <name>_thumbnail.png
set -e
cd "$(dirname "$0")"

usage() {
  sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-1}"
}

INPUT_JSON=""
DRAFT=""
TTS_ARGS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --draft) DRAFT="--scale=0.5 --crf=30" ;;
    --tts)
      [ -n "$2" ] || { echo "error: --tts needs a value" >&2; usage; }
      TTS_ARGS=(--tts "$2"); shift ;;
    -h|--help) usage 0 ;;
    -*) echo "error: unknown option '$1'" >&2; usage ;;
    *)
      [ -z "$INPUT_JSON" ] || { echo "error: only one topic file allowed (got '$INPUT_JSON' and '$1')" >&2; usage; }
      INPUT_JSON="$1" ;;
  esac
  shift
done

if [ -z "$INPUT_JSON" ]; then
  echo "error: topic JSON is required" >&2
  usage
fi
if [ ! -f "$INPUT_JSON" ]; then
  echo "error: topic file not found: $INPUT_JSON" >&2
  exit 1
fi

NAME=$(basename "$INPUT_JSON" .json)
OUT_DIR="out/$NAME"
mkdir -p "$OUT_DIR"
if [ -n "$DRAFT" ]; then OUT_MP4="$OUT_DIR/${NAME}_draft.mp4"; else OUT_MP4="$OUT_DIR/$NAME.mp4"; fi

BROWSER=""
[ -n "$REMOTION_BROWSER" ] && BROWSER="--browser-executable=$REMOTION_BROWSER --gl=swangle"

python3 pipeline.py "$INPUT_JSON" --out-dir "$OUT_DIR" "${TTS_ARGS[@]}"
npx remotion render src/index.ts UniversalExplainer "$OUT_MP4" --props=./build/compiled.json --concurrency=50% $DRAFT $BROWSER
[ -z "$DRAFT" ] && npx remotion still src/index.ts Thumbnail "$OUT_DIR/${NAME}_thumbnail.png" --props=./build/compiled.json $BROWSER
echo "Done. Everything is in $OUT_DIR/"
ls -1 "$OUT_DIR"
