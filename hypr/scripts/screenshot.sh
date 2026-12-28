#!/usr/bin/env bash
set -euo pipefail

DIR="${HOME}/Pictures/Screenshots"
mkdir -p "$DIR"
TS="$(date +%Y%m%d-%H%M%S)"
FILE="${DIR}/screenshot-${TS}.png"
MODE="${1:-region}"

case "$MODE" in
  region)
    geom="$(slurp -d)" || exit 0
    grim -g "$geom" - | wl-copy
    notify-send -e "Screenshot" "Region copied to clipboard"
    ;;
  annotate)
    geom="$(slurp -d)" || exit 0
    if command -v satty >/dev/null 2>&1; then
      grim -g "$geom" -t ppm - | satty \
        --filename - \
        --output-filename "$FILE" \
        --copy-command wl-copy \
        --early-exit
    else
      grim -g "$geom" "$FILE"
      wl-copy < "$FILE"
      notify-send -e "Screenshot" "Saved & copied (install satty for annotation)"
    fi
    ;;
  full)
    grim "$FILE"
    wl-copy < "$FILE"
    notify-send -e "Screenshot" "Full screen saved & copied"
    ;;
  *)
    echo "Usage: $0 {region|annotate|full}" >&2
    exit 1
    ;;
esac
