#!/usr/bin/env bash
# Baut die Laufzeit von Gradiums Phonon (npm-Paket phonon-tts) in einen Ordner:
#   phonon.js, phonon.worker.js, phonon_tts_bg.wasm, phonon_tts_simd_bg.wasm
# Die Modelldateien (config.json, tokenizer.json, model.q8.gguf, default-voice.safetensors)
# kommen von der Hugging-Face-Seite gradium/phonon-40m-de und liegen nicht im Repo.
# Lizenz des Modells: CC BY-NC 4.0, also nur nicht-kommerziell.
# Aufruf: ./build-pack.sh <paket-ordner> [ordner-mit-modelldateien]
set -euo pipefail
OUT="${1:?paket-ordner}"
MODEL="${2:-}"
WORK="$(mktemp -d)"
mkdir -p "$OUT"
(cd "$WORK" && npm pack phonon-tts@0.8.0 --silent >/dev/null && tar -xzf phonon-tts-0.8.0.tgz)
npx --yes esbuild "$WORK/package/index.js" --bundle --format=iife --global-name=Phonon \
  --define:import.meta.url='"https://mochi.invalid/"' --outfile="$OUT/phonon.js"
npx --yes esbuild "$WORK/package/worker.js" --bundle --format=esm \
  --define:import.meta.url='"https://mochi.invalid/"' --outfile="$OUT/phonon.worker.js"
cp "$WORK/package/wasm/phonon_tts_bg.wasm" "$WORK/package/wasm/phonon_tts_simd_bg.wasm" "$OUT/"
if [ -n "$MODEL" ]; then
  for f in config.json tokenizer.json model.q8.gguf default-voice.safetensors; do cp "$MODEL/$f" "$OUT/"; done
  [ -f "$MODEL/voice.safetensors" ] && cp "$MODEL/voice.safetensors" "$OUT/" || true
fi
rm -rf "$WORK"
