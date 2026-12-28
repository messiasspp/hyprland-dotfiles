#!/usr/bin/env bash
# Captures a lightweight thumbnail of the currently active Hyprland workspace.
set -euo pipefail

THUMB_DIR="/tmp/hypr-ws-thumbs"
mkdir -p "$THUMB_DIR"

ws_id="$(hyprctl activeworkspace -j 2>/dev/null | python3 -c 'import json, sys; print(json.load(sys.stdin).get("id", ""))' 2>/dev/null || true)"
case "$ws_id" in
  ''|*[!0-9]*) exit 0 ;;
esac

tmp="${THUMB_DIR}/ws-${ws_id}.png.tmp"
out="${THUMB_DIR}/ws-${ws_id}.png"

if grim -s 0.25 "$tmp" 2>/dev/null; then
  mv -f "$tmp" "$out"
else
  rm -f "$tmp"
fi
