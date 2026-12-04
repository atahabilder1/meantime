#!/usr/bin/env bash
# Download the two default Piper voices into voices/ (~120 MB, one time).
set -e
cd "$(dirname "$0")/../voices"
base=https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US
for v in "amy/medium/en_US-amy-medium" "ryan/medium/en_US-ryan-medium"; do
  f=$(basename "$v")
  [ -f "$f.onnx" ] || curl -L -o "$f.onnx" "$base/$v.onnx"
  [ -f "$f.onnx.json" ] || curl -L -o "$f.onnx.json" "$base/$v.onnx.json"
  echo "ok: $f"
done
