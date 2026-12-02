#!/bin/sh
# One command: sh build.sh  -> chico-xavier.mp4 (needs ffmpeg 7+ on PATH; the narration is generated first)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}
export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the library folder"; exit 1; }
cd "$LIB"
[ -f "$HERE/out/voice/l0.wav" ] || .venv/bin/python core/tts/tts.py "$HERE/lines.json" "$HERE/out/voice"
node core/render/events.mjs "$HERE"
node core/render/video.mjs "$HERE" --fps 24 --out "$HERE/out/video.mp4"
.venv/bin/python "$HERE/mix.py"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/chico-xavier.mp4" 24
